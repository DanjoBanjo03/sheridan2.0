import boto3
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

REGION = "us-east-1"
BUCKET_NAME = "daniel-digital-library-2026"
TABLE_NAME = "LibraryDocuments"

s3 = boto3.client("s3", region_name=REGION)
dynamodb = boto3.resource("dynamodb", region_name=REGION)
table = dynamodb.Table(TABLE_NAME)


def check_connection():
    s3.head_bucket(Bucket=BUCKET_NAME)
    print(f"Connected to S3 bucket: {BUCKET_NAME}")

    table.load()
    print(f"Connected to DynamoDB table: {TABLE_NAME}")

def add_document():
    title = input("Document title: ").strip()
    category = input("Category: ").strip()
    file_path = Path(input("File path: ").strip()).expanduser()

    if not title or not category:
        print("Title and category are required.")
        return

    if not file_path.is_file():
        print("File not found. Check the path and try again.")
        return

    document_id = str(uuid4())
    s3_key = f"documents/{document_id}/{file_path.name}"

    try:
        s3.upload_file(str(file_path), BUCKET_NAME, s3_key)
    except Exception as error:
        print(f"Upload failed: {error}")
        return

    try:
        table.put_item(Item={
            "document_id": document_id,
            "title": title,
            "category": category,
            "filename": file_path.name,
            "s3_key": s3_key,
            "uploaded_at": datetime.now(timezone.utc).isoformat()
        })
    except Exception as error:
        print(f"Could not save document details: {error}")
        try:
            s3.delete_object(Bucket=BUCKET_NAME, Key=s3_key)
            print("Removed the uploaded file because saving failed.")
        except Exception as cleanup_error:
            print(f"Could not remove the uploaded file: {cleanup_error}")
            print(f"File needing cleanup: {s3_key}")
        return

    print("Document added successfully!")
    print(f"Document ID: {document_id}")

def list_documents():
    try:
        response = table.scan()
        documents = response.get("Items", [])

        # Read additional pages if there are more results.
        while "LastEvaluatedKey" in response:
            response = table.scan(
                ExclusiveStartKey=response["LastEvaluatedKey"]
            )
            documents.extend(response.get("Items", []))

        if not documents:
            print("No documents found.")
            return

        for document in documents:
            print("-" * 40)
            print(f"ID: {document['document_id']}")
            print(f"Title: {document.get('title', '')}")
            print(f"Category: {document.get('category', '')}")
            print(f"Filename: {document.get('filename', '')}")
            print(f"Uploaded: {document.get('uploaded_at', '')}")

    except Exception as error:
        print(f"Could not list documents: {error}")

def download_document():
    document_id = input("Document ID: ").strip()

    try:
        response = table.get_item(
            Key={"document_id": document_id},
            ConsistentRead=True
        )
        document = response.get("Item")

        if not document:
            print("Document not found.")
            return

        download_folder = Path("downloads")
        download_folder.mkdir(exist_ok=True)
        destination = download_folder / Path(document["filename"]).name

        if destination.exists():
            confirm = input("File exists. Overwrite? (yes/no): ").strip().lower()
            if confirm != "yes":
                print("Download cancelled.")
                return

        s3.download_file(
            BUCKET_NAME,
            document["s3_key"],
            str(destination)
        )

        print(f"Downloaded to: {destination.resolve()}")

    except Exception as error:
        print(f"Download failed: {error}")


def delete_document():
    document_id = input("Document ID: ").strip()

    if not document_id:
        print("A document ID is required.")
        return

    try:
        response = table.get_item(
            Key={"document_id": document_id},
            ConsistentRead=True
        )
        document = response.get("Item")

        if not document:
            print("Document not found.")
            return

        confirm = input(
            f"Delete '{document['title']}'? (yes/no): "
        ).strip().lower()

        if confirm != "yes":
            print("Deletion cancelled.")
            return

        s3.delete_object(
            Bucket=BUCKET_NAME,
            Key=document["s3_key"]
        )

    except Exception as error:
        print(f"Could not complete S3 deletion: {error}")
        print("The database record has not been deleted.")
        return

    try:
        table.delete_item(Key={"document_id": document_id})
    except Exception as error:
        print(f"File removed, but database deletion failed: {error}")
        print("Retry deleting this document to remove its record.")
        return

    print("Document deleted from S3 and DynamoDB.")

if __name__ == "__main__":
    check_connection()