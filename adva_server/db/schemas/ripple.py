RIPPLE_COLLECTION = "ripple"

RIPPLE_JSON_SCHEMA = {
    "bsonType": "object",
    "required": ["kind", "source", "payload", "fetched_at"],
    "properties": {
        "_id": {"bsonType": "objectId"},
        "kind": {"bsonType": "string", "enum": ["graph", "nodes", "demo", "drop", "flood"]},
        "source": {"bsonType": "string", "enum": ["demo", "real"]},
        "payload": {"bsonType": ["object", "array"]},
        "fetched_at": {"bsonType": "string", "minLength": 1},
    },
    "additionalProperties": False,
}


async def apply_ripple_schema(database) -> None:
    collection_names = await database.list_collection_names()
    validator = {"$jsonSchema": RIPPLE_JSON_SCHEMA}
    if RIPPLE_COLLECTION not in collection_names:
        await database.create_collection(
            RIPPLE_COLLECTION,
            validator=validator,
            validationLevel="strict",
            validationAction="error",
        )
    else:
        await database.command(
            {
                "collMod": RIPPLE_COLLECTION,
                "validator": validator,
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )
    await database[RIPPLE_COLLECTION].create_index("kind", unique=True)
