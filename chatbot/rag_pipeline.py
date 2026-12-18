
from .academic_filter import is_academic_question,is_college_specific_question
from .embedding_service import generate_embedding
from .vector_store import search_chunks
from .llm_service import generate_answer


def get_rag_response(question):

    # Step 1: Check whether the question is academic
    if not is_academic_question(question):
       return {
    "answer": (
        "I'm designed to answer academic questions "
        "related to your study materials and college "
        "regulations. Please ask an academic question."
    ),
    "source": "Not applicable"
}

    # Step 2: Generate question embedding
    question_embedding = generate_embedding(question)

    # Step 3: Search relevant PDF information
    results = search_chunks(question_embedding)
    print("RETRIEVED CHUNKS:")
    print(results["documents"])
    print("DISTANCES:")
    print(results["distances"])
    context = ""

    if results and results["documents"]:
        best_distance =results["distances"][0][0]
        if best_distance <= 0.45:
            context = "\n".join(results["documents"][0])
    if is_college_specific_question(question) and not context:
            return {
        "answer": (
            "I couldn't find this information in the "
            "uploaded college documents."
        ),
        "source": "Not found in uploaded documents"
    }

    # Step 4: Generate answer using Llama
    answer = generate_answer(question, context)
    if context:
        source="Uploaded documents"
    else:
        source="General knowledge"


    return {
        "answer": answer,
        "source": source,
    }
