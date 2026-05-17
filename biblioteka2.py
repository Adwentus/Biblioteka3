from typing import List, Dict, Callable


# Jedna książka w systemie
class Book:
    def __init__(self, title: str, author: str, total_copies: int, available_copies: int):
        self._title = title
        self._author = author
        self._total_copies = total_copies       # ile sztuk w ogóle
        self._available_copies = available_copies  # ile jeszcze do wypożyczenia

    @property
    def title(self):
        return self._title

    @property
    def author(self):
        return self._author

    @property
    def total_copies(self):
        return self._total_copies

    @property
    def available_copies(self):
        return self._available_copies

    # Próba wypożyczenia (schodzimy z dostępnych o 1)
    def borrow(self):
        if self._available_copies > 0:
            self._available_copies -= 1
            return True
        return False

    # Próba zwrotu (zwiększamy dostępne, ale max do total)
    def return_book(self):
        if self._available_copies < self._total_copies:
            self._available_copies += 1
            return True
        return False

    def __str__(self):
        return f"\"{self._title}\" — {self._author}, dostępne: {self._available_copies}/{self._total_copies}"


# Baza pod czytelnika i bibliotekarza
class User:
    def __init__(self, login: str, password: str, role: str):
        self._login = login
        self._password = password
        self._role = role  # "Reader" albo "Librarian"

    @property
    def login(self):
        return self._login

    @property
    def role(self):
        return self._role

    # Proste sprawdzanie hasła (na zaliczenie wystarczy)
    def verify_password(self, password):
        return self._password == password


# Czytelnik – wypożycza, przedłuża, rezerwuje
class Reader(User):
    def __init__(self, login: str, password: str):
        super().__init__(login, password, "Reader")
        self._borrowed_books: List[Book] = []      # co mam na stanie
        self._extension_requests: List[Dict] = []  # moje prośby o przedłużenie
        self._reservations: List[Book] = []        # moje rezerwacje

    @property
    def borrowed_books(self):
        return self._borrowed_books.copy()

    @property
    def extension_requests(self):
        return self._extension_requests.copy()

    @property
    def reservations(self):
        return self._reservations.copy()

    # Standardowe wypożyczenie
    def borrow_book(self, book: Book):
        if book.borrow():
            self._borrowed_books.append(book)
            return True
        return False

    # Zwrot jednej książki
    def return_book(self, book: Book):
        if book in self._borrowed_books and book.return_book():
            self._borrowed_books.remove(book)
            return True
        return False

    # Składam request do bibliotekarza: przedłuż mi to
    def request_extension(self, book: Book, library):
        if book in self._borrowed_books:
            req = {
                'book': book,
                'reader_login': self._login,
                'status': 'pending'
            }
            self._extension_requests.append(req)
            library.add_extension_request(req)
            return True
        return False

    # Rezerwacja – tylko jak nic nie ma na stanie
    def reserve_book(self, book: Book, library):
        if book.available_copies == 0 and book not in self._reservations:
            self._reservations.append(book)
            library.add_reservation(self, book)
            return True
        return False


# Bibliotekarz – podgląd całości + decyzje
class Librarian(User):
    def __init__(self, login: str, password: str):
        super().__init__(login, password, "Librarian")

    def view_all_borrowings(self, library):
        return library.get_all_borrowings()

    # Tu zapada wyrok: przedłużamy albo nie
    def handle_extension_request(self, request: Dict, approve: bool, library):
        if request['status'] != 'pending':
            return False

        request['status'] = 'approved' if approve else 'rejected'

        # Ogarnij to też w obiekcie czytelnika
        reader = library.find_reader_by_login(request['reader_login'])
        if reader:
            for req in reader._extension_requests:
                if req['book'] == request['book'] and req['status'] == 'pending':
                    req['status'] = request['status']
                    break
        return True


# Silnik systemu – książki, użytkownicy, statystyki, menu
class Library:
    def __init__(self, name: str = "Biblioteka"):
        self._name = name
        self._books: Dict[str, Book] = {}             # tytuł -> Book
        self._users: Dict[str, User] = {}             # login -> User
        self._extension_requests_queue: List[Dict] = []  # prośby o przedłużenie
        self._reservations: Dict[str, List[str]] = {}    # tytuł -> loginy rezerwujących

    # Doklejenie nowej książki do katalogu
    def add_book(self, book: Book):
        self._books[book.title] = book

    # Rejestracja użytkownika
    def add_user(self, user: User):
        self._users[user.login] = user

    # Kolejka próśb o przedłużenie
    def add_extension_request(self, request: Dict):
        self._extension_requests_queue.append(request)

    # Dopisanie rezerwacji
    def add_reservation(self, reader: Reader, book: Book):
        self._reservations.setdefault(book.title, []).append(reader.login)

    def find_book_by_title(self, title: str):
        return self._books.get(title)

    def find_reader_by_login(self, login: str):
        user = self._users.get(login)
        return user if isinstance(user, Reader) else None

    # Logowanie: zwracamy obiekt usera albo None
    def authenticate(self, login: str, password: str):
        user = self._users.get(login)
        return user if user and user.verify_password(password) else None

    # Wszystkie aktywne wypożyczenia (dla bibliotekarza)
    def get_all_borrowings(self):
        return [
            {'book_title': book.title, 'reader_login': user.login}
            for user in self._users.values()
            if isinstance(user, Reader)
            for book in user.borrowed_books
        ]

    # Tylko te prośby, które jeszcze czekają na decyzję
    def get_pending_requests(self):
        return [r for r in self._extension_requests_queue if r['status'] == 'pending']

    def get_all_books(self):
        return list(self._books.values())

    # Szukanie książek po frazie + opcjonalnie tylko dostępne (filter + lambda)
    def search_books(self, phrase: str = "", only_available: bool = False):
        phrase = phrase.lower().strip()
        return list(
            filter(
                lambda b: (phrase in b.title.lower() or phrase in b.author.lower())
                and (not only_available or b.available_copies > 0),
                self._books.values()
            )
        )

    # Sortowanie listy książek po wybranym polu (sorted + lambda)
    def sort_books(self, books: List[Book], sort_by: str):
        key_map = {
            "title": lambda b: b.title.lower(),
            "author": lambda b: b.author.lower(),
            "available": lambda b: b.available_copies
        }
        return sorted(books, key=key_map.get(sort_by, lambda b: b.title.lower()))

    # Kto stoi w kolejce na dany tytuł
    def get_reservation_info(self, book: Book):
        return self._reservations.get(book.title, [])

    # Statystyki dla bibliotekarza
    def get_statistics(self):
        readers = [u for u in self._users.values() if isinstance(u, Reader)]

        # ile kto ma na stanie
        borrowed_counts = {r.login: len(r.borrowed_books) for r in readers}

        # najpopularniejsza = największa różnica total vs available
        popular_book = max(
            self._books.values(),
            key=lambda b: b.total_copies - b.available_copies,
            default=None
        )

        # suma wszystkich wypożyczeń
        active_borrowings = sum(map(lambda r: len(r.borrowed_books), readers))

        # sortujemy czytelników po liczbie wypożyczeń (malejąco)
        readers_sorted = sorted(readers, key=lambda r: len(r.borrowed_books), reverse=True)

        return {
            "most_popular_book": popular_book,
            "active_borrowings": active_borrowings,
            "readers_sorted": readers_sorted,
            "borrowed_counts": borrowed_counts
        }

    # Funkcja wyższego rzędu: bierze kolekcję i funkcję, która wie "jak to ładnie wypisać"
    def display_collection(self, items, formatter: Callable):
        for item in items:
            print(formatter(item))

    # Menu zależne od roli – co user może klikać
    def display_menu(self, user: User):
        print(f"\n=== MENU {user.role}: {user.login} ===")
        if user.role == "Reader":
            print("1. Moje wypożyczenia")
            print("2. Wypożycz książkę")
            print("3. Poproś o przedłużenie")
            print("4. Wyszukaj katalog")
            print("5. Posortuj katalog")
            print("6. Zarezerwuj niedostępną książkę")
            print("7. Wyloguj")
        else:
            print("1. Wszystkie wypożyczenia")
            print("2. Prośby o przedłużenie")
            print("3. Wyszukaj katalog")
            print("4. Posortuj katalog")
            print("5. Statystyki")
            print("6. Wyloguj")

    # Główna pętla programu – logowanie + obsługa menu
    def run(self):
        while True:
            login = input("Login: ").strip()
            password = input("Hasło: ").strip()
            user = self.authenticate(login, password)
            if not user:
                print("Błędne dane!")
                continue

            # tu jesteśmy zalogowani, kręcimy się po menu aż do wylogowania
            while True:
                self.display_menu(user)
                choice = input("Wybór: ").strip()

                if user.role == "Reader":
                    reader: Reader = user

                    if choice == "1":
                        print("Twoje książki:", [str(b) for b in reader.borrowed_books] or "brak")

                    elif choice == "2":
                        title = input("Tytuł: ").strip()
                        book = self.find_book_by_title(title)
                        if book:
                            print("OK" if reader.borrow_book(book) else "Błąd")
                        else:
                            print("Nie znaleziono")

                    elif choice == "3":
                        title = input("Tytuł do przedłużenia: ").strip()
                        book = self.find_book_by_title(title)
                        if book:
                            print("OK" if reader.request_extension(book, self) else "Błąd")
                        else:
                            print("Nie znaleziono")

                    elif choice == "4":
                        # search + ewentualne „tylko dostępne”
                        phrase = input("Fraza w tytule lub autorze: ").strip()
                        only_available = input("Tylko dostępne? (t/n): ").lower() == 't'
                        results = self.search_books(phrase, only_available)
                        self.display_collection(results, lambda b: str(b))

                    elif choice == "5":
                        # sortowanie wg wybranego kryterium
                        sort_by = input("Sortuj po (title/author/available): ").strip()
                        sorted_books = self.sort_books(self.get_all_books(), sort_by)
                        self.display_collection(sorted_books, lambda b: str(b))

                    elif choice == "6":
                        # rezerwacja tytułu, którego aktualnie nie ma na stanie
                        title = input("Tytuł do rezerwacji: ").strip()
                        book = self.find_book_by_title(title)
                        if book:
                            if reader.reserve_book(book, self):
                                print("Zarezerwowano")
                            else:
                                print("Nie można zarezerwować")
                        else:
                            print("Nie znaleziono")

                    elif choice == "7":
                        break

                    else:
                        print("Zły wybór")

                elif user.role == "Librarian":
                    librarian: Librarian = user

                    if choice == "1":
                        for b in librarian.view_all_borrowings(self):
                            print(f"{b['book_title']} — {b['reader_login']}")

                    elif choice == "2":
                        # obsługa kolejki próśb + info, czy ktoś czeka w rezerwacji
                        reqs = self.get_pending_requests()
                        if not reqs:
                            print("Brak próśb")
                        else:
                            display = [
                                f"{i}. {r['book'].title} — {r['reader_login']} "
                                f"(rezerwacja: {'tak' if self.get_reservation_info(r['book']) else 'nie'})"
                                for i, r in enumerate(reqs)
                            ]
                            print("\n".join(display))
                            try:
                                idx = int(input("Numer prośby: "))
                                approve = input("Akceptować? (t/n): ").lower() == 't'
                                print("OK" if librarian.handle_extension_request(reqs[idx], approve, self) else "Błąd")
                            except (ValueError, IndexError):
                                print("Zły numer")

                    elif choice == "3":
                        phrase = input("Fraza w tytule lub autorze: ").strip()
                        only_available = input("Tylko dostępne? (t/n): ").lower() == 't'
                        results = self.search_books(phrase, only_available)
                        self.display_collection(results, lambda b: str(b))

                    elif choice == "4":
                        sort_by = input("Sortuj po (title/author/available): ").strip()
                        sorted_books = self.sort_books(self.get_all_books(), sort_by)
                        self.display_collection(sorted_books, lambda b: str(b))

                    elif choice == "5":
                        # pakiet statystyk dla prowadzącego :)
                        stats = self.get_statistics()
                        popular = stats["most_popular_book"]
                        print("Najpopularniejsza książka:", popular.title if popular else "brak")
                        print("Liczba aktywnych wypożyczeń:", stats["active_borrowings"])
                        print("Czytelnicy wg liczby wypożyczeń:")
                        print(
                            "\n".join(
                                map(
                                    lambda r: f"{r.login} — {len(r.borrowed_books)}",
                                    stats["readers_sorted"]
                                )
                            ) or "brak"
                        )

                    elif choice == "6":
                        break

                    else:
                        print("Zły wybór")


# === SETUP DEMO-DANYCH ===

library = Library()

book1 = Book("Harry Potter", "J.K. Rowling", 3, 3)
book2 = Book("Władca Pierścieni", "Tolkien", 2, 2)
book3 = Book("Duna", "Frank Herbert", 4, 4)
library.add_book(book1)
library.add_book(book2)
library.add_book(book3)

reader1 = Reader("janek", "1234")
reader2 = Reader("anna", "5678")
librarian1 = Librarian("bibliotekarz", "admin")

library.add_user(reader1)
library.add_user(reader2)
library.add_user(librarian1)

# od razu coś wypożyczone, żeby statystyki nie były puste
reader1.borrow_book(book1)
reader2.borrow_book(book2)

if __name__ == "__main__":
    print("=== SYSTEM BIBLIOTECZNY ===")
    library.run()