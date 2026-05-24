from datetime import date, datetime, timedelta

from sqlalchemy import (
    create_engine,
    String,
    Integer,
    Date,
    ForeignKey,
    Table,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    Session,
)

from sqlalchemy import (
    create_engine,
    String,
    Integer,
    Date,
    ForeignKey,
    Table,
    Column,
)

engine = create_engine("sqlite:///library.db", echo=False)


class Base(DeclarativeBase):
    pass


book_author = Table(
    "book_author",
    Base.metadata,
    Column(
        "book_id",
        ForeignKey("books.id"),
        primary_key=True
    ),
    Column(
        "author_id",
        ForeignKey("authors.id"),
        primary_key=True
    ),
)


class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    isbn: Mapped[str] = mapped_column(String(50), unique=True)
    year_published: Mapped[int]
    available_copies: Mapped[int]

    authors: Mapped[list["Author"]] = relationship(
        secondary=book_author,
        back_populates="books",
    )

    borrowings: Mapped[list["Borrowing"]] = relationship(
        back_populates="book",
        cascade="all, delete-orphan",
    )


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    bio: Mapped[str | None] = mapped_column(String(500), nullable=True)

    books: Mapped[list[Book]] = relationship(
        secondary=book_author,
        back_populates="authors",
    )


class Member(Base):
    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    membership_date: Mapped[date]

    borrowings: Mapped[list["Borrowing"]] = relationship(
        back_populates="member",
        cascade="all, delete-orphan",
    )


class Borrowing(Base):
    __tablename__ = "borrowings"

    id: Mapped[int] = mapped_column(primary_key=True)

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id")
    )

    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id")
    )

    checkout_date: Mapped[date]
    due_date: Mapped[date]

    return_date: Mapped[date | None] = mapped_column(
        nullable=True
    )

    book: Mapped[Book] = relationship(
        back_populates="borrowings"
    )

    member: Mapped[Member] = relationship(
        back_populates="borrowings"
    )


Base.metadata.create_all(engine)

def add_author(name, bio=None):
    with Session(engine) as session:
        author = Author(name=name, bio=bio)
        session.add(author)
        session.commit()


def add_member(name, email):
    with Session(engine) as session:
        member = Member(
            name=name,
            email=email,
            membership_date=date.today(),
        )
        session.add(member)
        session.commit()


def add_book(title, isbn, year, copies, author_ids):
    with Session(engine) as session:
        authors = (
            session.query(Author)
            .filter(Author.id.in_(author_ids))
            .all()
        )

        book = Book(
            title=title,
            isbn=isbn,
            year_published=year,
            available_copies=copies,
            authors=authors,
        )

        session.add(book)
        session.commit()


def list_books():
    with Session(engine) as session:
        books = session.query(Book).all()

        for book in books:
            names = ", ".join(a.name for a in book.authors)
            print(
                f"{book.id}: {book.title} "
                f"({book.available_copies} copies) "
                f"- {names}"
            )

def search_books(title):
    with Session(engine) as session:
        books = (
            session.query(Book)
            .filter(Book.title.ilike(f"%{title}%"))
            .all()
        )

        for book in books:
            print(book.title)

def find_books_by_author(author_name):
    with Session(engine) as session:
        author = (
            session.query(Author)
            .filter(Author.name.ilike(f"%{author_name}%"))
            .first()
        )

        if not author:
            print("Author not found")
            return

        for book in author.books:
            print(book.title)

def checkout_book(book_id, member_id):
    with Session(engine) as session:
        book = session.get(Book, book_id)

        if not book:
            print("Book not found")
            return

        if book.available_copies < 1:
            print("No copies available")
            return

        borrowing = Borrowing(
            book_id=book_id,
            member_id=member_id,
            checkout_date=date.today(),
            due_date=date.today() + timedelta(days=14),
        )

        book.available_copies -= 1

        session.add(borrowing)
        session.commit()

        print("Book checked out")

def return_book(borrowing_id):
    with Session(engine) as session:
        borrowing = session.get(
            Borrowing,
            borrowing_id
        )

        if not borrowing:
            print("Borrowing not found")
            return

        if borrowing.return_date:
            print("Already returned")
            return

        borrowing.return_date = date.today()
        borrowing.book.available_copies += 1

        session.commit()

        print("Book returned")

def member_borrowings(member_id):
    with Session(engine) as session:
        records = (
            session.query(Borrowing)
            .filter(
                Borrowing.member_id == member_id,
                Borrowing.return_date.is_(None),
            )
            .all()
        )

        for r in records:
            print(
                f"{r.book.title} "
                f"(Due: {r.due_date})"
            )

def overdue_books():
    with Session(engine) as session:
        today = date.today()

        records = (
            session.query(Borrowing)
            .filter(
                Borrowing.return_date.is_(None),
                Borrowing.due_date < today,
            )
            .all()
        )

        for r in records:
            print(
                f"{r.book.title} - "
                f"{r.member.name} - "
                f"Due {r.due_date}"
            )

def update_member_email(member_id, new_email):
    with Session(engine) as session:
        member = session.get(Member, member_id)

        if member:
            member.email = new_email
            session.commit()

def delete_book(book_id):
    with Session(engine) as session:
        active = (
            session.query(Borrowing)
            .filter(
                Borrowing.book_id == book_id,
                Borrowing.return_date.is_(None),
            )
            .first()
        )

        if active:
            print("Cannot delete borrowed book")
            return

        book = session.get(Book, book_id)

        if book:
            session.delete(book)
            session.commit()

def delete_member(member_id):
    with Session(engine) as session:
        active = (
            session.query(Borrowing)
            .filter(
                Borrowing.member_id == member_id,
                Borrowing.return_date.is_(None),
            )
            .first()
        )

        if active:
            print("Member has active borrowings")
            return

        member = session.get(Member, member_id)

        if member:
            session.delete(member)
            session.commit()

def seed_data():
    with Session(engine) as session:

        if session.query(Book).first():
            return

        a1 = Author(name="George Orwell")
        a2 = Author(name="Harper Lee")
        a3 = Author(name="J.K. Rowling")

        session.add_all([a1, a2, a3])

        b1 = Book(
            title="1984",
            isbn="111",
            year_published=1949,
            available_copies=3,
            authors=[a1],
        )

        b2 = Book(
            title="Animal Farm",
            isbn="112",
            year_published=1945,
            available_copies=2,
            authors=[a1],
        )

        b3 = Book(
            title="To Kill a Mockingbird",
            isbn="113",
            year_published=1960,
            available_copies=2,
            authors=[a2],
        )

        b4 = Book(
            title="Harry Potter 1",
            isbn="114",
            year_published=1997,
            available_copies=4,
            authors=[a3],
        )

        b5 = Book(
            title="Harry Potter 2",
            isbn="115",
            year_published=1998,
            available_copies=4,
            authors=[a3],
        )

        m1 = Member(
            name="Alice",
            email="alice@test.com",
            membership_date=date.today(),
        )

        m2 = Member(
            name="Bob",
            email="bob@test.com",
            membership_date=date.today(),
        )

        m3 = Member(
            name="Carol",
            email="carol@test.com",
            membership_date=date.today(),
        )

        m4 = Member(
            name="David",
            email="david@test.com",
            membership_date=date.today(),
        )

        session.add_all(
            [b1, b2, b3, b4, b5, m1, m2, m3, m4]
        )

        session.commit()

        borrowings = [
            Borrowing(
                book_id=1,
                member_id=1,
                checkout_date=date.today() - timedelta(days=20),
                due_date=date.today() - timedelta(days=6),
            ),
            Borrowing(
                book_id=2,
                member_id=2,
                checkout_date=date.today() - timedelta(days=10),
                due_date=date.today() + timedelta(days=4),
            ),
            Borrowing(
                book_id=3,
                member_id=3,
                checkout_date=date.today() - timedelta(days=25),
                due_date=date.today() - timedelta(days=11),
                return_date=date.today() - timedelta(days=5),
            ),
            Borrowing(
                book_id=4,
                member_id=4,
                checkout_date=date.today(),
                due_date=date.today() + timedelta(days=14),
            ),
            Borrowing(
                book_id=5,
                member_id=1,
                checkout_date=date.today(),
                due_date=date.today() + timedelta(days=14),
            ),
            Borrowing(
                book_id=1,
                member_id=2,
                checkout_date=date.today() - timedelta(days=40),
                due_date=date.today() - timedelta(days=26),
                return_date=date.today() - timedelta(days=20),
            ),
        ]

        session.add_all(borrowings)
        session.commit()

def menu():
    while True:

        print("\nLibrary Management System")
        print("1. Add a book")
        print("2. Add a member")
        print("3. Search books")
        print("4. Check out a book")
        print("5. Return a book")
        print("6. View member borrowings")
        print("7. View overdue books")
        print("8. Exit")

        choice = input("Choose: ")

        if choice == "1":
            title = input("Title: ")
            isbn = input("ISBN: ")
            year = int(input("Year: "))
            copies = int(input("Copies: "))

            author_ids = list(
                map(
                    int,
                    input(
                        "Author IDs (comma separated): "
                    ).split(",")
                )
            )

            add_book(
                title,
                isbn,
                year,
                copies,
                author_ids,
            )

        elif choice == "2":
            name = input("Name: ")
            email = input("Email: ")
            add_member(name, email)

        elif choice == "3":
            term = input("Search title: ")
            search_books(term)

        elif choice == "4":
            book_id = int(input("Book ID: "))
            member_id = int(input("Member ID: "))
            checkout_book(book_id, member_id)

        elif choice == "5":
            borrowing_id = int(
                input("Borrowing ID: ")
            )
            return_book(borrowing_id)

        elif choice == "6":
            member_id = int(
                input("Member ID: ")
            )
            member_borrowings(member_id)

        elif choice == "7":
            overdue_books()

        elif choice == "8":
            break

if __name__ == "__main__":
    seed_data()
    menu()