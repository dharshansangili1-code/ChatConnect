from flask_socketio import SocketIO, join_room, emit
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db_connection


app = Flask(__name__)
app.secret_key = "chatconnect_secret_key"
socketio = SocketIO(app, cors_allowed_origins="*")


# HOME PAGE
@app.route("/")
def home():
    return redirect(url_for("login"))


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            sql = """
                INSERT INTO users (username, email, phone, password)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(
                sql,
                (username, email, phone, hashed_password)
            )

            connection.commit()

            flash("Registration Successful! Please Login.")
            return redirect(url_for("login"))

        except Exception as e:

            if connection:
                connection.rollback()

            flash("Registration Error: " + str(e))

        finally:

            if cursor:
                cursor.close()

            if connection:
                connection.close()

    return render_template("register.html")


# USER LOGIN - EMAIL OR PHONE
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        login_id = request.form["login_id"]
        password = request.form["password"]

        connection = None
        cursor = None

        try:
            connection = get_db_connection()

            cursor = connection.cursor(dictionary=True)

            sql = """
                SELECT * FROM users
                WHERE email = %s OR phone = %s
            """

            cursor.execute(sql, (login_id, login_id))

            user = cursor.fetchone()

            if user and check_password_hash(user["password"], password):

                session["user_id"] = user["id"]
                session["username"] = user["username"]

                return redirect(url_for("chat"))

            flash("Invalid email/phone number or password!")

        except Exception as e:
            flash("Login Error: " + str(e))

        finally:

            if cursor:
                cursor.close()

            if connection:
                connection.close()

    return render_template("login.html")


# CHAT PAGE

@app.route("/chat")
def chat():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT id, username, status_message, is_online
            FROM users
            WHERE id != %s
            ORDER BY username ASC
        """

        cursor.execute(sql, (session["user_id"],))
        users = cursor.fetchall()

        return render_template("chat.html", users=users)

    except Exception as e:
        return "Error loading contacts: " + str(e)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

@app.route("/private-chat/<int:receiver_id>")
def private_chat(receiver_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get the selected contact
        cursor.execute(
            "SELECT id, username FROM users WHERE id = %s",
            (receiver_id,)
        )
        receiver = cursor.fetchone()

        if not receiver or receiver_id == session["user_id"]:
            return redirect(url_for("chat"))

        # Get previous messages
        sql = """
            SELECT *
            FROM messages
            WHERE (sender_id = %s AND receiver_id = %s)
               OR (sender_id = %s AND receiver_id = %s)
            ORDER BY created_at ASC
        """

        cursor.execute(
            sql,
            (session["user_id"], receiver_id,
             receiver_id, session["user_id"])
        )
        messages = cursor.fetchall()

        return render_template(
            "chat.html",
            users=[],
            receiver=receiver,
            messages=messages
        )

    except Exception as e:
        return "Private chat error: " + str(e)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    
@app.route("/create-group", methods=["GET", "POST"])
def create_group():
    if "user_id" not in session:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            group_name = request.form.get("group_name", "").strip()
            selected_ids = request.form.getlist("member_ids")

            if not group_name:
                flash("Please enter a group name.")
                return redirect(url_for("create_group"))

            # Convert selected member IDs into integers
            member_ids = set()

            for member_id in selected_ids:
                try:
                    member_ids.add(int(member_id))
                except ValueError:
                    continue

            # Do not add the creator twice
            member_ids.discard(session["user_id"])

            if not member_ids:
                flash("Please select at least one group member.")
                return redirect(url_for("create_group"))

            # Check that selected users really exist
            placeholders = ",".join(["%s"] * len(member_ids))

            cursor.execute(
                f"SELECT id FROM users WHERE id IN ({placeholders})",
                tuple(member_ids)
            )

            valid_ids = [user["id"] for user in cursor.fetchall()]

            if not valid_ids:
                flash("No valid members selected.")
                return redirect(url_for("create_group"))

            # Create the group
            cursor.execute(
                """
                INSERT INTO `groups` (group_name, created_by)
                VALUES (%s, %s)
                """,
                (group_name, session["user_id"])
            )

            group_id = cursor.lastrowid

            # Add the group creator
            cursor.execute(
                """
                INSERT INTO group_members (group_id, user_id)
                VALUES (%s, %s)
                """,
                (group_id, session["user_id"])
            )

            # Add selected members
            for member_id in valid_ids:
                cursor.execute(
                    """
                    INSERT INTO group_members (group_id, user_id)
                    VALUES (%s, %s)
                    """,
                    (group_id, member_id)
                )

            connection.commit()

            flash("Group created successfully!")
            return redirect(url_for("chat"))

        # Load users for the member selection list
        cursor.execute(
            """
            SELECT id, username
            FROM users
            WHERE id != %s
            ORDER BY username
            """,
            (session["user_id"],)
        )

        users = cursor.fetchall()

        return render_template("groups.html", users=users)

    except Exception as e:
        if connection:
            connection.rollback()

        print("Group creation error:", e)
        flash("Unable to create group. Please check the server Terminal.")
        return redirect(url_for("chat"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
        

@app.route("/send-message/<int:receiver_id>", methods=["POST"])
def send_message(receiver_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    message_text = request.form.get("message", "").strip()

    if not message_text:
        return redirect(url_for("private_chat", receiver_id=receiver_id))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Check that the receiver exists
        cursor.execute(
            "SELECT id FROM users WHERE id = %s",
            (receiver_id,)
        )
        receiver = cursor.fetchone()

        if not receiver or receiver_id == session["user_id"]:
            return redirect(url_for("chat"))

        sql = """
            INSERT INTO messages
            (sender_id, receiver_id, message, message_type)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            sql,
            (session["user_id"], receiver_id, message_text, "text")
        )

        connection.commit()

    except Exception as e:
        if connection:
            connection.rollback()
        return "Message sending error: " + str(e)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("private_chat", receiver_id=receiver_id))

# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))
@socketio.on("connect")
def handle_connect(auth=None):
    if "user_id" not in session:
        return False

    user_room = f"user_{session['user_id']}"
    join_room(user_room)


@socketio.on("private_message")
def handle_private_message(data):

    if "user_id" not in session:
        return

    sender_id = session["user_id"]

    try:
        receiver_id = int(data.get("receiver_id"))
        message_text = data.get("message", "").strip()

        if not message_text or len(message_text) > 5000:
            return

        if receiver_id == sender_id:
            return

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, username FROM users WHERE id = %s",
            (receiver_id,)
        )
        receiver = cursor.fetchone()

        if not receiver:
            cursor.close()
            connection.close()
            return

        sql = """
            INSERT INTO messages
            (sender_id, receiver_id, message, message_type)
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            sql,
            (sender_id, receiver_id, message_text, "text")
        )

        connection.commit()

        message_id = cursor.lastrowid

        cursor.execute(
            "SELECT created_at FROM messages WHERE id = %s",
            (message_id,)
        )
        saved_message = cursor.fetchone()

        payload = {
            "sender_id": sender_id,
            "sender_name": session["username"],
            "receiver_id": receiver_id,
            "message": message_text,
            "created_at": str(saved_message["created_at"])
        }

        # Send to the sender
        socketio.emit(
            "new_message",
            payload,
            to=f"user_{sender_id}"
        )

        # Send to the receiver
        socketio.emit(
            "new_message",
            payload,
            to=f"user_{receiver_id}"
        )

        cursor.close()
        connection.close()

    except Exception as e:
        print("Real-time message error:", e)
        socketio.emit(
            "message_error",
            {"error": "Unable to send message."},
            to=f"user_{sender_id}"
        )

# START FLASK SERVER
if __name__ == "__main__":
    socketio.run(
        app,
        host="127.0.0.1",
        port=5001,
        debug=True
    )
