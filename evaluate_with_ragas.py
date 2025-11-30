"""
RAGAS evaluation script for the CUAD vector database
Evaluates the RAG system using RAGAS metrics
"""

import os
import json
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_pinecone import PineconeVectorStore
from langchain_core.prompts import ChatPromptTemplate
from pinecone import Pinecone
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
    answer_correctness,
)
from datasets import Dataset

# Load environment variables
load_dotenv()

# Get API keys
google_api_key = os.environ.get("GOOGLE_API_KEY")
pinecone_api_key = os.environ.get("PINECONE_API_KEY")

if not google_api_key or not pinecone_api_key:
    raise ValueError("API keys not found in environment variables")

# Initialize components
print("Initializing components...")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
pc = Pinecone(api_key=pinecone_api_key)
index = pc.Index("contract-bot")
vector_store = PineconeVectorStore(index=index, embedding=embeddings)

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-pro",
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
)

# Define RAG prompt template
rag_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful AI assistant specialized in contract analysis. Use the provided context to answer questions about contracts accurately and concisely."),
    ("human", "Context: {context}\n\nQuestion: {question}\n\nAnswer:"),
])

def retrieve_contexts(query: str, k: int = 3):
    """Retrieve relevant contexts from vector store"""
    results = vector_store.similarity_search(query, k=k)
    return [doc.page_content for doc in results]

def generate_answer(question: str, contexts: list[str]) -> str:
    """Generate answer using LLM with retrieved contexts"""
    context_text = "\n\n".join(contexts)
    formatted_prompt = rag_prompt.invoke({
        "context": context_text,
        "question": question
    })
    response = llm.invoke(formatted_prompt)
    return response.content

# Load CUAD dataset to create evaluation dataset
print("Loading CUAD dataset for evaluation...")
with open("CUAD_v1.json", "r", encoding="utf-8") as f:
    cuad_data = json.load(f)

# Extract questions and answers from CUAD dataset
print("Extracting evaluation samples...")
evaluation_samples = []

for contract in cuad_data.get("data", [])[:10]:  # Limit to first 10 contracts for evaluation
    title = contract.get("title", "Unknown")
    paragraphs = contract.get("paragraphs", [])
    
    for paragraph in paragraphs:
        context = paragraph.get("context", "")
        qas = paragraph.get("qas", [])
        
        for qa in qas:
            question = qa.get("question", "")
            answers = qa.get("answers", [])
            is_impossible = qa.get("is_impossible", True)
            
            # Only use questions with answers
            if answers and not is_impossible and context:
                # Extract ground truth answer text
                ground_truth = answers[0].get("text", "") if answers else ""
                
                if ground_truth and question:
                    evaluation_samples.append({
                        "question": question,
                        "ground_truth": ground_truth,
                        "contexts": [context],  # Use the paragraph context as ground truth context
                    })
        
        # Limit samples per contract
        if len(evaluation_samples) >= 50:
            break
    
    if len(evaluation_samples) >= 50:
        break

print(f"Prepared {len(evaluation_samples)} evaluation samples")

# Generate answers and retrieve contexts for each question
print("Generating answers and retrieving contexts...")
evaluation_data = []

for sample in evaluation_samples:
    question = sample["question"]
    
    # Retrieve contexts from vector store
    retrieved_contexts = retrieve_contexts(question, k=3)
    
    # Generate answer
    try:
        answer = generate_answer(question, retrieved_contexts)
        
        evaluation_data.append({
            "question": question,
            "answer": answer,
            "contexts": retrieved_contexts,
            "ground_truth": sample["ground_truth"],
        })
    except Exception as e:
        print(f"Error processing question: {e}")
        continue

print(f"Generated {len(evaluation_data)} evaluation samples")

# Convert to RAGAS Dataset format
if evaluation_data:
    dataset_dict = {
        "question": [item["question"] for item in evaluation_data],
        "answer": [item["answer"] for item in evaluation_data],
        "contexts": [item["contexts"] for item in evaluation_data],
        "ground_truth": [item["ground_truth"] for item in evaluation_data],
    }
    
    dataset = Dataset.from_dict(dataset_dict)
    
    # Run RAGAS evaluation
    print("\nRunning RAGAS evaluation...")
    print("This may take a while...")
    
    result = evaluate(
        dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
            answer_correctness,
        ],
    )
    
    print("\n" + "="*50)
    print("RAGAS Evaluation Results")
    print("="*50)
    print(result)
    
    # Save results to file
    results_dict = result.to_dict()
    with open("ragas_evaluation_results.json", "w") as f:
        json.dump(results_dict, f, indent=2)
    
    print("\nResults saved to ragas_evaluation_results.json")
else:
    print("No evaluation data generated. Please check your dataset and vector store.")

