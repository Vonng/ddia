"""Match a chapter's topic across editions while retaining its printed number in URLs."""

V2 = (
    "architecture-trade-offs", "nonfunctional-requirements", "data-models",
    "storage-and-retrieval", "encoding-and-evolution", "replication", "sharding",
    "transactions", "distributed-systems", "consistency-and-consensus",
    "batch-processing", "stream-processing", "streaming-systems", "doing-the-right-thing",
)
CHAPTERS = {"v2": V2, "v1": (*V2[1:12], "future-of-data-systems")}


def chapter_file(stem, edition="v2"):
    """Return the source basename for a public chN slug or a supporting page."""
    if stem.startswith("ch") and stem[2:].isdigit():
        number = int(stem[2:])
        if 1 <= number <= len(CHAPTERS[edition]):
            return CHAPTERS[edition][number - 1]
    return stem


def public_stem(topic, edition="v2"):
    topics = CHAPTERS[edition]
    return f"ch{topics.index(topic) + 1}" if topic in topics else topic
