from dataclasses import dataclass
from itertools import count
from typing import Optional

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

# ==================================================
# 1. DATA MODEL
# ==================================================
@dataclass
class Ticket:
    id: int
    title: str
    description: str
    category: str
    status: str = "Open"


# ==================================================
# 2. CHAIN OF RESPONSIBILITY PATTERN
# ==================================================
class ValidationHandler:
    def __init__(self):
        self._next: Optional["ValidationHandler"] = None

    def set_next(self, handler: "ValidationHandler"):
        self._next = handler
        return handler

    def handle(self, data: dict) -> Optional[str]:
        error = self.validate(data)
        if error:
            return error
        if self._next:
            return self._next.handle(data)
        return None

    def validate(self, data: dict) -> Optional[str]:
        return None


class TitleRequiredHandler(ValidationHandler):
    def validate(self, data: dict) -> Optional[str]:
        if not data.get("title", "").strip():
            return "Title is required."
        return None


class DescriptionLengthHandler(ValidationHandler):
    def validate(self, data: dict) -> Optional[str]:
        description = data.get("description", "").strip()
        if len(description) < 10:
            return (
                "Description must contain "
                "at least 10 characters."
            )
        return None


class CategoryHandler(ValidationHandler):
    ALLOWED_CATEGORIES = {"IT", "Account", "Other"}

    def validate(self, data: dict) -> Optional[str]:
        if data.get("category") not in self.ALLOWED_CATEGORIES:
            return "Please choose a valid category."
        return None


def build_validation_chain():
    title_handler = TitleRequiredHandler()
    description_handler = DescriptionLengthHandler()
    category_handler = CategoryHandler()

    title_handler.set_next(
        description_handler
    ).set_next(category_handler)

    return title_handler


# ==================================================
# 3. INTERPRETER PATTERN
# ==================================================
class QueryExpression:
    def matches(self, ticket: Ticket) -> bool:
        raise NotImplementedError


class AllExpression(QueryExpression):
    def matches(self, ticket: Ticket) -> bool:
        return True


class StatusExpression(QueryExpression):
    def __init__(self, status: str):
        self.status = status

    def matches(self, ticket: Ticket) -> bool:
        return ticket.status.lower() == self.status.lower()


class CategoryExpression(QueryExpression):
    def __init__(self, category: str):
        self.category = category

    def matches(self, ticket: Ticket) -> bool:
        return ticket.category.lower() == self.category.lower()


class AndExpression(QueryExpression):
    def __init__(self, expressions):
        self.expressions = expressions

    def matches(self, ticket: Ticket) -> bool:
        return all(
            expression.matches(ticket)
            for expression in self.expressions
        )


class QueryInterpreter:
    ALLOWED_STATUSES = {"open", "resolved"}
    ALLOWED_CATEGORIES = {"it", "account", "other"}

    @classmethod
    def parse(cls, query: str) -> QueryExpression:
        query = (query or "").strip()

        if not query or query.lower() == "all":
            return AllExpression()

        expressions = []

        for token in query.split():
            if ":" not in token:
                raise ValueError(
                    f"Invalid filter: {token}. "
                    "Use status:open or category:IT."
                )

            key, value = token.split(":", 1)
            key = key.lower()
            value = value.strip()

            if (
                    key == "status"
                    and value.lower() in cls.ALLOWED_STATUSES
            ):
                expressions.append(StatusExpression(value))

            elif (
                    key == "category"
                    and value.lower() in cls.ALLOWED_CATEGORIES
            ):
                categories = {
                    "it": "IT",
                    "account": "Account",
                    "other": "Other",
                }
                expressions.append(
                    CategoryExpression(categories[value.lower()])
                )

            else:
                raise ValueError(
                    f"Invalid filter: {token}. "
                    "Check the status or category value."
                )

        return AndExpression(expressions)


# ==================================================
# 4. ITERATOR PATTERN
# ==================================================
class TicketIterator:
    def __init__(self, tickets):
        self._tickets = list(tickets)
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index >= len(self._tickets):
            raise StopIteration

        ticket = self._tickets[self._index]
        self._index += 1
        return ticket


# ==================================================
# 5. COMMAND PATTERN
# ==================================================
class AddTicketCommand:
    def __init__(self, title, description, category):
        self.title = title.strip()
        self.description = description.strip()
        self.category = category

    def execute(self, mediator):
        return mediator.add_ticket(
            self.title,
            self.description,
            self.category,
        )


class ResolveTicketCommand:
    def __init__(self, ticket_id: int):
        self.ticket_id = ticket_id

    def execute(self, mediator):
        return mediator.resolve_ticket(self.ticket_id)


class DeleteTicketCommand:
    def __init__(self, ticket_id: int):
        self.ticket_id = ticket_id

    def execute(self, mediator):
        return mediator.delete_ticket(self.ticket_id)


# ==================================================
# 6. MEDIATOR PATTERN
# ==================================================
class HelpDeskMediator:
    def __init__(self):
        self._tickets = []
        self._ids = count(1)
        self.validator = build_validation_chain()

        self.add_ticket(
            "Computer will not start",
            "The computer does not turn on when I press the power button.",
            "IT",
        )
        self.add_ticket(
            "Cannot access account",
            "I cannot sign in to my university account.",
            "Account",
        )
        self.add_ticket(
            "Wi-Fi connection issue",
            "The computer cannot connect to the classroom Wi-Fi network.",
            "IT",
        )

    def add_ticket(self, title, description, category):
        data = {
            "title": title,
            "description": description,
            "category": category,
        }

        error = self.validator.handle(data)
        if error:
            raise ValueError(error)

        ticket = Ticket(
            id=next(self._ids),
            title=title.strip(),
            description=description.strip(),
            category=category,
            status="Open",
        )
        self._tickets.append(ticket)
        return ticket

    def find_ticket(self, ticket_id: int) -> Optional[Ticket]:
        return next(
            (
                ticket
                for ticket in self._tickets
                if ticket.id == ticket_id
            ),
            None,
        )

    def resolve_ticket(self, ticket_id: int) -> bool:
        ticket = self.find_ticket(ticket_id)
        if ticket is None:
            return False

        ticket.status = "Resolved"
        return True

    def delete_ticket(self, ticket_id: int) -> bool:
        ticket = self.find_ticket(ticket_id)
        if ticket is None:
            return False

        self._tickets.remove(ticket)
        return True

    def get_tickets(self, query="all"):
        expression = QueryInterpreter.parse(query)

        matching_tickets = [
            ticket
            for ticket in self._tickets
            if expression.matches(ticket)
        ]

        return list(TicketIterator(matching_tickets))


# ==================================================
# 7. FLASK APPLICATION
# ==================================================
app = Flask(__name__)
app.config["SECRET_KEY"] = "classroom-demo-key"

mediator = HelpDeskMediator()


@app.get("/")
def index():
    query = request.args.get("filter", "all")
    error = None

    try:
        tickets = mediator.get_tickets(query)
    except ValueError as exc:
        tickets = mediator.get_tickets("all")
        error = str(exc)

    return render_template(
        "index.html",
        tickets=tickets,
        current_filter=query,
        error=error,
    )


@app.post("/add")
def add_ticket():
    command = AddTicketCommand(
        request.form.get("title", ""),
        request.form.get("description", ""),
        request.form.get("category", ""),
    )

    try:
        command.execute(mediator)
        flash("Ticket added successfully.", "success")
    except ValueError as exc:
        flash(str(exc), "error")

    return redirect(url_for("index"))


@app.post("/resolve/<int:ticket_id>")
def resolve_ticket(ticket_id: int):
    success = ResolveTicketCommand(ticket_id).execute(mediator)

    if success:
        flash("Ticket marked as resolved.", "success")
    else:
        flash("Ticket was not found.", "error")

    return redirect(url_for("index"))


@app.post("/delete/<int:ticket_id>")
def delete_ticket(ticket_id: int):
    success = DeleteTicketCommand(ticket_id).execute(mediator)

    if success:
        flash("Ticket deleted.", "success")
    else:
        flash("Ticket was not found.", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)