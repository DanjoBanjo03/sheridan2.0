
import json
import boto3
import uuid
from datetime import datetime, timezone
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table("CloudDeskTickets")


def response(status, data):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type"
        },
        "body": json.dumps(data)
    }


def validate(body):
    if not isinstance(body, dict):
        return "Invalid request body"

    for field in ["title", "description"]:
        if not isinstance(body.get(field), str):
            return f"{field} is required"

        if not body[field].strip():
            return f"{field} cannot be empty"

    if body.get("priority") not in [
        "Low", "Medium", "High"
    ]:
        return "Invalid priority"

    if body.get("status", "Open") not in [
        "Open", "In Progress", "Resolved"
    ]:
        return "Invalid status"

    return None


def lambda_handler(event, context):

    method = event.get("httpMethod")
    params = event.get("pathParameters") or {}
    ticket_id = params.get("id")

    try:

        if method == "OPTIONS":
            return response(200, {})

        if method == "POST":

            body = json.loads(event.get("body") or "{}")
            error = validate(body)

            if error:
                return response(400, {"error": error})

            ticket = {
                "ticketId": str(uuid.uuid4()),
                "title": body["title"].strip(),
                "description": body["description"].strip(),
                "priority": body["priority"],
                "status": body.get("status", "Open"),
                "createdAt": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            table.put_item(Item=ticket)

            return response(201, ticket)

        if method == "GET" and ticket_id:

            result = table.get_item(
                Key={"ticketId": ticket_id},
                ConsistentRead=True
            )

            if "Item" not in result:
                return response(404, {
                    "error": "Ticket not found"
                })

            return response(200, result["Item"])

        if method == "GET":

            result = table.scan(ConsistentRead=True)
            items = result["Items"]

            while "LastEvaluatedKey" in result:
                result = table.scan(
                    ExclusiveStartKey=result["LastEvaluatedKey"],
                    ConsistentRead=True
                )
                items.extend(result["Items"])

            return response(200, items)

        if method == "PUT" and ticket_id:

            body = json.loads(event.get("body") or "{}")
            error = validate(body)

            if error:
                return response(400, {"error": error})

            result = table.update_item(
                Key={"ticketId": ticket_id},
                UpdateExpression=(
                    "SET title = :t, description = :d, "
                    "priority = :p, #s = :s"
                ),
                ExpressionAttributeNames={
                    "#s": "status"
                },
                ExpressionAttributeValues={
                    ":t": body["title"].strip(),
                    ":d": body["description"].strip(),
                    ":p": body["priority"],
                    ":s": body.get("status", "Open")
                },
                ConditionExpression="attribute_exists(ticketId)",
                ReturnValues="ALL_NEW"
            )

            return response(200, result["Attributes"])

        if method == "DELETE" and ticket_id:

            table.delete_item(
                Key={"ticketId": ticket_id},
                ConditionExpression="attribute_exists(ticketId)"
            )

            return response(200, {
                "message": "Ticket deleted successfully"
            })

        return response(405, {
            "error": "Method not allowed"
        })

    except json.JSONDecodeError:
        return response(400, {
            "error": "Invalid JSON"
        })

    except ClientError as e:

        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(404, {
                "error": "Ticket not found"
            })

        print(str(e))

        return response(500, {
            "error": "Database operation failed"
        })

    except Exception as e:

        print(str(e))

        return response(500, {
            "error": "Internal server error"
        })
