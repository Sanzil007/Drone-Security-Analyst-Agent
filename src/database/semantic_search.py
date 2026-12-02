
import chromadb

VECTOR_PATH = "data/chroma_db"

client = chromadb.PersistentClient(path=VECTOR_PATH)

collection = client.get_or_create_collection(
    name="drone_security_events"
)


def search_events(query, results=5):

    print("\n" + "=" * 50)
    print("DRONE SECURITY SEMANTIC SEARCH")
    print("=" * 50)

    if collection.count() == 0:
        print("No events available.")
        return

    output = collection.query(
        query_texts=[query],
        n_results=min(results, collection.count())
    )

    documents = output["documents"][0]
    distances = output["distances"][0]
    ids = output["ids"][0]

    for i, document in enumerate(documents):

        print(f"\nResult {i + 1}")
        print("-" * 35)
        print("Alert ID:", ids[i])
        print("Event:", document)
        print("Distance:", round(distances[i], 4))

    print("\nSEARCH COMPLETED!")


if __name__ == "__main__":

    while True:

        query = input(
            "\nEnter security search query (or exit): "
        )

        if query.lower() == "exit":
            break

        if query.strip():
            search_events(query)
