from app.rag.vector_store import (
    add_documents,
    search_documents,
    collection_count,
    get_collection,
)


TEST_COLLECTION = "rag_vector_store_test"


def test_vector_store_add_and_retrieve():
    collection = get_collection(TEST_COLLECTION)

    # Ensure a clean test collection.
    client = collection._client
    client.delete_collection(TEST_COLLECTION)

    documents = [
        (
            "Chocolate brown is an important autumn fashion colour. "
            "It works well with tailored trousers and oversized coats."
        ),
        (
            "Linen dresses are popular for summer because the fabric "
            "is lightweight and breathable."
        ),
    ]

    metadata = [
        {
            "source": "stockline_test",
            "category": "fashion_trend",
            "season": "autumn",
        },
        {
            "source": "stockline_test",
            "category": "product_knowledge",
            "season": "summer",
        },
    ]

    result = add_documents(
        documents=documents,
        ids=["test_brown_trend", "test_linen_dress"],
        metadatas=metadata,
        collection_name=TEST_COLLECTION,
    )

    assert result["status"] == "success"
    assert collection_count(TEST_COLLECTION) == 2

    matches = search_documents(
        query="Which colours are relevant for autumn fashion?",
        n_results=1,
        collection_name=TEST_COLLECTION,
    )

    assert len(matches) == 1
    assert matches[0]["id"] == "test_brown_trend"
    assert "chocolate brown" in matches[0]["document"].lower()
    assert matches[0]["metadata"]["season"] == "autumn"

    # Confirm persistence using a newly created collection client.
    reopened_collection = get_collection(TEST_COLLECTION)
    assert reopened_collection.count() == 2

    client.delete_collection(TEST_COLLECTION)
