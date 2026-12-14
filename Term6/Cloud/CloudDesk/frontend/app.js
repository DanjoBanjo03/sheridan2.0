
const API_URL =
    "https://p4kwpj28ad.execute-api.us-east-1.amazonaws.com/prod/tickets";

const $ = id => document.getElementById(id);

let tickets = [];
let busy = false;

async function request(method, id = "", data = null) {
    const url = id
        ? `${API_URL}/${encodeURIComponent(id)}`
        : API_URL;

    const options = { method };

    if (data !== null) {
        options.headers = {
            "Content-Type": "application/json"
        };
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);
    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "Request failed");
    }

    return result;
}

function showMessage(message, type = "success") {
    $("message").textContent = message;
    $("message").className = type;
}

async function runAction(action) {
    if (busy) return;

    busy = true;
    setButtonsDisabled(true);

    try {
        await action();
    } catch (error) {
        showMessage(error.message, "error");
        console.error(error);
    } finally {
        busy = false;
        setButtonsDisabled(false);
    }
}

function setButtonsDisabled(disabled) {
    document.querySelectorAll("button").forEach(button => {
        button.disabled = disabled;
    });
}

async function loadTickets() {
    const result = await request("GET");

    if (!Array.isArray(result)) {
        throw new Error("Unexpected API response");
    }

    tickets = result.sort((a, b) =>
        new Date(b.createdAt) - new Date(a.createdAt)
    );

    updateStats();
    renderTickets();
}

function updateStats() {
    $("totalCount").textContent = tickets.length;

    $("openCount").textContent = tickets.filter(
        t => t.status === "Open"
    ).length;

    $("progressCount").textContent = tickets.filter(
        t => t.status === "In Progress"
    ).length;

    $("resolvedCount").textContent = tickets.filter(
        t => t.status === "Resolved"
    ).length;
}

function createPill(text, className) {
    const span = document.createElement("span");

    span.textContent = text;
    span.className = `pill ${className}`;

    return span;
}

function renderTickets() {
    const search = $("search").value.toLowerCase();
    const filter = $("filter").value;

    const filtered = tickets.filter(ticket => {
        const matchesSearch =
            ticket.title.toLowerCase().includes(search) ||
            ticket.description.toLowerCase().includes(search);

        const matchesStatus =
            filter === "All" || ticket.status === filter;

        return matchesSearch && matchesStatus;
    });

    const list = $("ticketList");
    list.replaceChildren();

    if (filtered.length === 0) {
        const row = list.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 5;
        cell.textContent = "No tickets found.";
        cell.style.textAlign = "center";

        return;
    }

    filtered.forEach(ticket => {
        const row = list.insertRow();

        const ticketCell = row.insertCell();

        const title = document.createElement("strong");
        title.textContent = ticket.title;

        const description = document.createElement("p");
        description.textContent = ticket.description;

        ticketCell.append(title, description);

        const priorityCell = row.insertCell();

        const priorityClasses = {
            Low: "low",
            Medium: "medium",
            High: "high"
        };

        priorityCell.append(
            createPill(
                ticket.priority,
                priorityClasses[ticket.priority] || ""
            )
        );

        const statusCell = row.insertCell();

        const statusClasses = {
            Open: "open-status",
            "In Progress": "in-progress",
            Resolved: "resolved-status"
        };

        statusCell.append(
            createPill(
                ticket.status,
                statusClasses[ticket.status] || ""
            )
        );

        const dateCell = row.insertCell();

        dateCell.textContent =
            new Date(ticket.createdAt).toLocaleDateString();

        const actionCell = row.insertCell();

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.className = "secondary";
        editButton.disabled = busy;

        editButton.addEventListener("click", () => {
            runAction(() => editTicket(ticket.ticketId));
        });

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.className = "delete";
        deleteButton.disabled = busy;

        deleteButton.addEventListener("click", () => {
            runAction(() => deleteTicket(ticket.ticketId));
        });

        actionCell.append(editButton, deleteButton);
    });
}

async function editTicket(id) {
    const ticket = await request("GET", id);

    $("ticketId").value = ticket.ticketId;
    $("title").value = ticket.title;
    $("description").value = ticket.description;
    $("priority").value = ticket.priority;
    $("status").value = ticket.status;

    $("formHeading").textContent = "Edit Ticket";
    $("submitButton").textContent = "Save Changes";
    $("cancelButton").hidden = false;

    $("ticketForm").scrollIntoView({
        behavior: "smooth"
    });

    $("title").focus();
}

function resetForm() {
    $("ticketForm").reset();
    $("ticketId").value = "";
    $("formHeading").textContent = "Create Ticket";
    $("submitButton").textContent = "Create Ticket";
    $("cancelButton").hidden = true;
}

$("ticketForm").addEventListener("submit", event => {
    event.preventDefault();

    runAction(async () => {
        const id = $("ticketId").value;

        const data = {
            title: $("title").value.trim(),
            description: $("description").value.trim(),
            priority: $("priority").value,
            status: $("status").value
        };

        if (!data.title || !data.description) {
            throw new Error(
                "Title and description are required."
            );
        }

        if (id) {
            await request("PUT", id, data);
        } else {
            await request("POST", "", data);
        }

        resetForm();

        const message = id
            ? "Ticket updated successfully."
            : "Ticket created successfully.";

        try {
            await loadTickets();
            showMessage(message);
        } catch (error) {
            showMessage(
                message + " Please refresh the ticket list.",
                "error"
            );
        }
    });
});

async function deleteTicket(id) {
    const confirmed = window.confirm(
        "Are you sure you want to delete this ticket?"
    );

    if (!confirmed) return;

    await request("DELETE", id);

    if ($("ticketId").value === id) {
        resetForm();
    }

    try {
        await loadTickets();
        showMessage("Ticket deleted successfully.");
    } catch (error) {
        showMessage(
            "Ticket deleted. Please refresh the list.",
            "error"
        );
    }
}

$("cancelButton").addEventListener("click", resetForm);

$("search").addEventListener("input", renderTickets);

$("filter").addEventListener("change", renderTickets);

$("refreshButton").addEventListener("click", () => {
    runAction(async () => {
        await loadTickets();
        showMessage("Tickets refreshed.");
    });
});

runAction(loadTickets);
