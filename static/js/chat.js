const socket = io();

// ==========================================
// PRIVATE CHAT
// ==========================================

const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("messageInput");
const messagesArea = document.getElementById("messagesArea");

if (messageForm && messageInput && messagesArea) {

    const currentUserId = Number(messageForm.dataset.currentUserId);
    const receiverId = Number(messageForm.dataset.receiverId);

    function scrollToBottom() {
        messagesArea.scrollTop = messagesArea.scrollHeight;
    }

    function displayPrivateMessage(data) {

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

        timeElement.textContent = new Date(data.created_at)
            .toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit"
            });

        messageDiv.appendChild(textDiv);
        messageDiv.appendChild(timeElement);

        messagesArea.appendChild(messageDiv);
        scrollToBottom();
    }

   messageForm.addEventListener("submit", function(event) {

    const message = messageInput.value.trim();

    if (!message) {
        event.preventDefault();
        return;
    }

    // If Socket.IO is connected, send without reloading.
    // Otherwise, allow the normal Flask POST form submission.
    if (socket && socket.connected) {

        event.preventDefault();

        socket.emit("private_message", {
            receiver_id: receiverId,
            message: message
        });

        messageInput.value = "";
        messageInput.focus();
    }

});

    socket.on("new_message", function(data) {

        const senderId = Number(data.sender_id);
        const targetId = Number(data.receiver_id);

        const belongsToThisChat =
            (senderId === currentUserId && targetId === receiverId) ||
            (senderId === receiverId && targetId === currentUserId);

        if (belongsToThisChat) {
            displayPrivateMessage(data);
        }

    });

    socket.on("message_error", function(data) {
        alert(data.error || "Unable to send message.");
    });

    scrollToBottom();
}


// ==========================================
// GROUP CHAT
// ==========================================

const groupMessageForm = document.getElementById("groupMessageForm");
const groupMessageInput = document.getElementById("groupMessageInput");
const groupMessagesArea = document.getElementById("groupMessagesArea");

if (groupMessageForm && groupMessageInput && groupMessagesArea) {

    const groupId = Number(groupMessageForm.dataset.groupId);
    const currentUserId = Number(
        groupMessageForm.dataset.currentUserId
    );

    function scrollGroupToBottom() {
        groupMessagesArea.scrollTop = groupMessagesArea.scrollHeight;
    }

    // Join the selected group room
    socket.emit("join_group", {
        group_id: groupId
    });

    // Display new group messages
    function displayGroupMessage(data) {

        const messageDiv = document.createElement("div");
        messageDiv.classList.add("message");

        if (Number(data.sender_id) === currentUserId) {
            messageDiv.classList.add("sent");
        } else {
            messageDiv.classList.add("received");

            const senderName = document.createElement("strong");
            senderName.classList.add("group-sender-name");
            senderName.textContent = data.sender_name || "Group member";

            messageDiv.appendChild(senderName);
        }

        const textDiv = document.createElement("div");
        textDiv.classList.add("message-text");
        textDiv.textContent = data.message;

        const timeElement = document.createElement("small");
        timeElement.classList.add("message-time");

        timeElement.textContent = new Date(data.created_at)
            .toLocaleTimeString([], {
                hour: "2-digit",
                minute: "2-digit"
            });

        messageDiv.appendChild(textDiv);
        messageDiv.appendChild(timeElement);

        groupMessagesArea.appendChild(messageDiv);

        scrollGroupToBottom();
    }

    // Send group message
    groupMessageForm.addEventListener("submit", function(event) {

        event.preventDefault();

        const message = groupMessageInput.value.trim();

        if (!message) return;

        if (!socket.connected) {
            alert("Not connected to the chat server.");
            return;
        }

        socket.emit("group_message", {
            group_id: groupId,
            message: message
        });

        groupMessageInput.value = "";
        groupMessageInput.focus();

    });

    // Receive group messages
    socket.on("new_group_message", function(data) {

        if (Number(data.group_id) === groupId) {
            displayGroupMessage(data);
        }

    });

    socket.on("group_error", function(data) {
        alert(data.error || "Group messaging error.");
    });

    scrollGroupToBottom();
}


// ==========================================
// CONTACT SEARCH
// ==========================================

const contactSearch = document.getElementById("contactSearch");

if (contactSearch) {

    contactSearch.addEventListener("input", function() {

        const searchText = this.value.toLowerCase();

        const contacts = document.querySelectorAll(".contact-item");

        contacts.forEach(function(contact) {

            const usernameElement = contact.querySelector(".contact-info h4");

            if (!usernameElement) return;

            const username = usernameElement.textContent.toLowerCase();

            contact.style.display = username.includes(searchText)
                ? "flex"
                : "none";

        });

    });

}
