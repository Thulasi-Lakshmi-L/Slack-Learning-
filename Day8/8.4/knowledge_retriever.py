import re
import math
from pathlib import Path
from collections import Counter


# Knowledge base folder
BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge_base"

# Words that do not contribute much to search relevance
STOP_WORDS = {
    "what", "is", "are", "the", "a", "an", "to", "for",
    "of", "in", "on", "how", "can", "i", "do", "does",
    "my", "me", "and", "or", "with", "under", "about",
    "please", "tell", "explain", "give", "could", "would"
}


def tokenize(text):
    """Convert text into searchable words."""
    words = re.findall(r"[a-z0-9]+", text.lower())

    return [
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    ]


def load_documents():
    """Load all Markdown documents from the knowledge base."""

    documents = []

    if not KNOWLEDGE_DIR.exists():
        return documents

    for file_path in KNOWLEDGE_DIR.glob("*.md"):
        content = file_path.read_text(encoding="utf-8")

        # Split documents into paragraphs
        paragraphs = re.split(r"\n\s*\n", content)

        for paragraph in paragraphs:
            paragraph = paragraph.strip()

            if not paragraph:
                continue

            # Ignore Markdown headings
            if paragraph.startswith("#"):
                continue

            documents.append({
                "source": file_path.name,
                "text": paragraph,
                "tokens": tokenize(paragraph)
            })

    return documents


def calculate_scores(query, documents):
    """Rank document paragraphs using TF-IDF cosine similarity."""

    query_tokens = tokenize(query)

    if not query_tokens or not documents:
        return []

    query_counts = Counter(query_tokens)

    # Calculate how common each word is across paragraphs
    total_documents = len(documents)
    document_frequency = Counter()

    for document in documents:
        document_frequency.update(set(document["tokens"]))

    def idf(word):
        return math.log(
            (total_documents + 1) /
            (document_frequency.get(word, 0) + 1)
        ) + 1

    def make_vector(tokens):
        counts = Counter(tokens)

        return {
            word: (count / len(tokens)) * idf(word)
            for word, count in counts.items()
        } if tokens else {}

    query_vector = make_vector(query_tokens)
    results = []

    for document in documents:
        document_vector = make_vector(document["tokens"])

        common_words = set(query_vector) & set(document_vector)

        dot_product = sum(
            query_vector[word] * document_vector[word]
            for word in common_words
        )

        query_length = math.sqrt(
            sum(value ** 2 for value in query_vector.values())
        )

        document_length = math.sqrt(
            sum(value ** 2 for value in document_vector.values())
        )

        if query_length and document_length:
            score = dot_product / (
                query_length * document_length
            )
        else:
            score = 0

        results.append({
            "source": document["source"],
            "text": document["text"],
            "score": score
        })

    return sorted(
        results,
        key=lambda item: item["score"],
        reverse=True
    )


def answer_question(question):
    """Retrieve relevant information and cite its source."""

    documents = load_documents()

    if not documents:
        return (
            "I don't know. The knowledge base contains no documents."
        )

    results = calculate_scores(question, documents)

    # Minimum relevance threshold
    MIN_SCORE = 0.12

    relevant_results = [
        result for result in results
        if result["score"] >= MIN_SCORE
    ][:3]

    if not relevant_results:
        return (
            "I don't know. The available documents don't cover "
            "this question."
        )

    answer = "*Energy Rebate Navigator – Answer*\n\n"

    answer += "Based on the available knowledge documents:\n\n"

    cited_sources = set()

    for result in relevant_results:
        answer += f"• {result['text']}\n\n"
        cited_sources.add(result["source"])

    answer += "*Sources:*\n"

    for source in sorted(cited_sources):
        answer += f"• `{source}`\n"

    return answer


# Local testing
if __name__ == "__main__":

    while True:
        question = input("\nAsk a question (type exit to stop): ")

        if question.lower() == "exit":
            break

        print("\n" + answer_question(question))