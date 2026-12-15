import os
import socket
from urllib.parse import quote_plus
from dotenv import load_dotenv
load_dotenv()

from pymongo import MongoClient, ReturnDocument

from .models.timetable_model import TimetableModel, TimetableStatus

# Resolve MongoDB's Host name
try:
    socket.gethostbyname("mongodb")
    HOST_NAME = "mongodb"
except socket.gaierror:
    HOST_NAME = "localhost"

# Set up db connection
MONGO_USER = quote_plus(os.environ["MONGO_ROOT_USER"])
MONGO_PASSWORD = quote_plus(os.environ["MONGO_ROOT_PASSWORD"])
client = MongoClient(
    f"mongodb://{MONGO_USER}:{MONGO_PASSWORD}@{HOST_NAME}:27017/"
)
database = client["autoscheduler"]
timetable_collection = database.get_collection("timetables")


def document_to_timetable_model(document: dict):

    # backwards compatibility
    if isinstance(document.get("is_public"), str):
        document["is_public"] = document["is_public"].capitalize()

    if "source" not in document:
        source = document.get("csv_filename", document.get("csv_filenames", "")) or ""
        document["source"] = ", ".join(source) if isinstance(source, list) else source

    for property in ["created_by", "created_at", "modified_at"]:
        if property not in document:
            document[property] = ""

    if "status" not in document:
        document["status"] = TimetableStatus.COMPLETED

    return TimetableModel.model_validate(document)


def timetable_model_to_document(timetable_model: TimetableModel):
    return timetable_model.model_dump()


def add_timetable(timetable: TimetableModel):
    return timetable_collection.insert_one(timetable_model_to_document(timetable))

def get_timetable_count(created_by: str):
    return timetable_collection.count_documents(
        {
            "$or": [
                {"is_public": {"$in": ["Yes", "yes"]}},
                {"created_by": created_by},
            ]
        }
    )

def get_timetables(created_by: str, page: int = 0, page_size: int = 0):
    return [
        document_to_timetable_model(t)
        for t in timetable_collection.find(
            {
                "$or": [
                    {"is_public": {"$in": ["Yes", "yes"]}},
                    {"created_by": created_by},
                ]
            }
        )
        .sort("id", -1)
        .skip(page * page_size)
        .limit(page_size)
    ]

def get_timetable(
    timetable_id: int,
    created_by: str | None = None,
):
    query = {"id": timetable_id}

    if created_by:
        query["$or"] = [
            {"is_public": {"$in": ["Yes", "yes"]}},
            {"created_by": created_by},
        ]

    doc = timetable_collection.find_one(query)
    return document_to_timetable_model(doc) if doc else None


def insert_placeholder_timetable(placeholder_timetable: TimetableModel):
    """Insert a placeholder timetable, and return the reserved id.

    Args:
        placeholder_timetable (TimetableModel): Placeholder timetable that hasn't been generated yet. The id will be ignored and replaced with the next available id.

    Returns:
        int: The ID that was assigned to this timetable.
    """

    timetable_doc = timetable_model_to_document(placeholder_timetable)
    timetable_doc.pop("id", None)

    cursor = timetable_collection.find().sort("id", -1).limit(1)
    if timetables := list(cursor):
        next_id = timetables[0]["id"] + 1
        timetable_collection.insert_one({"id": next_id, **timetable_doc})
        return next_id
    else:
        timetable_collection.insert_one({"id": 1, **timetable_doc})
        return 1


def rename_timetable(timetable_id: int, new_name: str):
    document = timetable_collection.find_one_and_update(
        filter={"id": timetable_id},
        update={"$set": {"name": new_name}},
        return_document=ReturnDocument.AFTER,
    )
    return document_to_timetable_model(document) if document else None


def update_timetable_visibility(timetable_id: int, is_public: str):
    document = timetable_collection.find_one_and_update(
        filter={"id": timetable_id},
        update={"$set": {"is_public": is_public}},
        return_document=ReturnDocument.AFTER,
    )
    return document_to_timetable_model(document) if document else None


def set_timetable_status(timetable_id: int, status: TimetableStatus, info: str = ""):
    return timetable_collection.find_one_and_update(
        filter={"id": timetable_id},
        update={"$set": {"status": status, "info": info}},
        return_document=ReturnDocument.AFTER,
    )


def delete_timetable(timetable_id: int):
    document = timetable_collection.find_one_and_delete({"id": timetable_id})
    return document_to_timetable_model(document) if document else None


def check_timetable_exists(timetable_id: int):
    return get_timetable(timetable_id) is not None


def replace_timetable(timetable_id: int, new_timetable: TimetableModel):
    return timetable_collection.find_one_and_replace(
        filter={"id": timetable_id},
        replacement=timetable_model_to_document(new_timetable),
        return_document=ReturnDocument.AFTER,
    )
