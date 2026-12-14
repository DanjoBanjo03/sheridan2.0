from aws_service import (
    add_document,
    list_documents,
    download_document,
    delete_document,
)


def main():
    actions = {
        "1": add_document,
        "2": list_documents,
        "3": download_document,
        "4": delete_document,
    }

    while True:
        print("\nDIGITAL LIBRARY")
        print("1. Add document")
        print("2. View documents")
        print("3. Download document")
        print("4. Delete document")
        print("0. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            break

        action = actions.get(choice)

        if action:
            action()
        else:
            print("Invalid option. Enter 0, 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()