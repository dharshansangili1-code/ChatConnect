const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("messageInput");
const messagesArea = document.getElementById("messagesArea");

if (messageForm && messageInput && messagesArea) {
    const currentUserId = Number(
        messageForm.dataset.currentUserId
    );

    const receiverId = Number(
        messageForm.dataset.receiverId
    );

    // Connect to the Flask-SocketIO server
    const socket = io();

    // Scroll to the latest message
    function scrollToBottom() {
        messagesArea.scrollTop = messagesArea.scrollHeight;
    }

    // Display a message safely

function displayMessage(data) {
    const messageDiv = document.createElement("div");

    messageDiv.classList.add("message");

    if (Number(data.sender_id) === currentUserId) {
        messageDiv.classList.add("sent");
    } else {
        messageDiv.classList.add("received");
    }

    const textDiv = document.createElement("div");
    textDiv.classList.add("message-text");
    textDiv.textContent = data.message;

    const timeElement = document.createElement("small");
    timeElement.classList.add("message-time");

    const messageDate = new Date(data.created_at);

    timeElement.textContent = messageDate.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit"
    });

    messageDiv.appendChild(textDiv);
    messageDiv.appendChild(timeElement);

    messagesArea.appendChild(messageDiv);
    scrollToBottom();
}

    socket.on("connect", () => {
        console.log("Connected to ChatConnect real-time server!");
    });

    socket.on("connect_error", (error) => {
        console.error("Socket connection error:", error.message);
    });

    // Send a message
    messageForm.addEventListener("submit", (event) => {
        event.preventDefault();

        const message = messageInput.value.trim();

        if (!message) {
            return;
        }

        if (!socket.connected) {
            alert("Not connected to the chat server. Please try again.");
            return;
        }

        socket.emit("private_message", {
            receiver_id: receiverId,
            message: message
        });

        messageInput.value = "";
        messageInput.focus();
    });

    // Receive messages from the server
    socket.on("new_message", (data) => {
        const senderId = Number(data.sender_id);
        const targetId = Number(data.receiver_id);

        const belongsToThisChat =
            (senderId === currentUserId && targetId === receiverId) ||
            (senderId === receiverId && targetId === currentUserId);

        if (belongsToThisChat) {
            displayMessage(data);
        }
    });

    socket.on("message_error", (data) => {
        alert(data.error || "Unable to send message.");
    });

    scrollToBottom();
}

// Search contacts by username
const contactSearch = document.getElementById("contactSearch");

if (contactSearch) {
    contactSearch.addEventListener("input", function () {
        const searchText = this.value.toLowerCase();

        const contacts = document.querySelectorAll(".contact-item");

        contacts.forEach((contact) => {
            const username = contact
                .querySelector(".contact-info h4")
                .textContent.toLowerCase();

            if (username.includes(searchText)) {
                contact.style.display = "flex";
            } else {
                contact.style.display = "none";
            }
        });
    });
}
