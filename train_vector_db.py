"""
Script to train vector database on CUAD_v1.json dataset
Uses Google Generative AI embeddings and Pinecone vector store
Includes RAGAS evaluation setup
"""

import os
import json
from uuid import uuid4
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_core.documents import Document
from pinecone import Pinecone, ServerlessSpec
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load environment variables
load_dotenv()

# Get API keys from environment
google_api_key = os.environ.get("GOOGLE_API_KEY")
pinecone_api_key = os.environ.get("PINECONE_API_KEY")

if not google_api_key:
    raise ValueError("GOOGLE_API_KEY not found in environment variables")
if not pinecone_api_key:
    raise ValueError("PINECONE_API_KEY not found in environment variables")

print("Initializing Google Generative AI Embeddings...")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

# Test embedding to get dimension
print("Testing embedding dimension...")
test_vector = embeddings.embed_query("test")
embedding_dimension = len(test_vector)
print(f"Embedding dimension: {embedding_dimension}")

# Initialize Pinecone
print("Initializing Pinecone...")
pc = Pinecone(api_key=pinecone_api_key)

index_name = "contract-bot"

# Check if index exists and verify dimension
index_exists = index_name in [idx.name for idx in pc.list_indexes()]

if index_exists:
    # Check the dimension of existing index
    index_stats = pc.describe_index(index_name)
    existing_dimension = index_stats.dimension
    print(f"Index '{index_name}' already exists with dimension {existing_dimension}.")
    
    if existing_dimension != embedding_dimension:
        print(f"Dimension mismatch! Index has {existing_dimension}, but embeddings are {embedding_dimension}.")
        print(f"Deleting existing index '{index_name}'...")
        pc.delete_index(index_name)
        print("Index deleted. Creating new index with correct dimension...")
        index_exists = False
    else:
        print(f"Dimension matches ({embedding_dimension}). Using existing index.")

# Create index if it doesn't exist or was deleted
if not index_exists:
    print(f"Creating index '{index_name}' with dimension {embedding_dimension}...")
    pc.create_index(
        name=index_name,
        dimension=embedding_dimension,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )
    print("Index created successfully!")

# Connect to the index
index = pc.Index(index_name)

# Initialize vector store
vector_store = PineconeVectorStore(index=index, embedding=embeddings)

# Load CUAD dataset
print("Loading CUAD_v1.json...")
with open("CUAD_v1.json", "r", encoding="utf-8") as f:
    cuad_data = json.load(f)

print(f"Dataset version: {cuad_data.get('version', 'unknown')}")
print(f"Number of contracts: {len(cuad_data.get('data', []))}")

# Process documents and extract metadata
print("Processing documents...")
documents = []
document_count = 0

for contract in cuad_data.get("data", []):
    title = contract.get("title", "Unknown")
    paragraphs = contract.get("paragraphs", [])
    
    for para_idx, paragraph in enumerate(paragraphs):
        context = paragraph.get("context", "")
        qas = paragraph.get("qas", [])
        
        if not context:
            continue
        
        # Extract question types and metadata from QAs
        question_types = []
        has_answers = False
        
        for qa in qas:
            question = qa.get("question", "")
            qa_id = qa.get("id", "")
            is_impossible = qa.get("is_impossible", True)
            answers = qa.get("answers", [])
            
            # Extract question type from ID (format: TITLE__QuestionType)
            if "__" in qa_id:
                question_type = qa_id.split("__")[-1]
                question_types.append(question_type)
            
            if answers and not is_impossible:
                has_answers = True
        
        # Create document with metadata (keep metadata small to avoid Pinecone limits)
        # Truncate title if too long (Pinecone metadata limit is 40KB total)
        truncated_title = title[:200] if len(title) > 200 else title
        
        # Limit question types string length
        question_types_str = ", ".join(set(question_types)) if question_types else "None"
        if len(question_types_str) > 500:
            question_types_str = question_types_str[:500] + "..."
        
        # Prepare minimal metadata
        metadata = {
            "title": truncated_title,
            "para_idx": para_idx,
            "q_types": question_types_str[:500],
            "num_q": len(qas),
            "has_ans": has_answers,
        }
        
        # Check metadata size (JSON serialization size - what Pinecone sees)
        metadata_json = json.dumps(metadata)
        metadata_size = len(metadata_json.encode('utf-8'))  # Size in bytes
        
        # If metadata is still too large, reduce further
        if metadata_size > 30000:  # Leave some buffer below 40KB limit
            # Keep only essential fields
            metadata = {
                "title": truncated_title[:100],
                "para_idx": para_idx,
            }
        
        # Chunk very long contexts to avoid issues
        # Pinecone can handle large vectors, but we'll chunk for better retrieval
        max_chunk_size = 10000  # characters per chunk
        if len(context) > max_chunk_size:
            # Split long contexts into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=max_chunk_size,
                chunk_overlap=200,
                length_function=len,
            )
            chunks = text_splitter.split_text(context)
            
            for chunk_idx, chunk in enumerate(chunks):
                chunk_metadata = metadata.copy()
                chunk_metadata["chunk_idx"] = chunk_idx
                chunk_metadata["total_chunks"] = len(chunks)
                
                doc = Document(
                    page_content=chunk,
                    metadata=chunk_metadata
                )
                documents.append(doc)
                document_count += 1
        else:
            # Create document with metadata
            doc = Document(
                page_content=context,
                metadata=metadata
            )
            documents.append(doc)
            document_count += 1
        
        # Limit for testing (remove this to process all documents)
        # Uncomment the next line to limit processing
        # if document_count >= 100:
        #     break
    
    # Uncomment to limit number of contracts processed
    # if len(documents) >= 1000:
    #     break

print(f"Processed {len(documents)} documents")

# Add documents to vector store in batches
print("Adding documents to vector store...")
batch_size = 100
uuids = [str(uuid4()) for _ in range(len(documents))]

for i in range(0, len(documents), batch_size):
    batch_docs = documents[i:i+batch_size]
    batch_ids = uuids[i:i+batch_size]
    
    print(f"Adding batch {i//batch_size + 1}/{(len(documents)-1)//batch_size + 1} ({len(batch_docs)} documents)...")
    vector_store.add_documents(documents=batch_docs, ids=batch_ids)

print(f"Successfully added {len(documents)} documents to vector store!")

# Test similarity search
print("\nTesting similarity search...")
test_query = "What are the terms and conditions of the contract?"
results = vector_store.similarity_search(
    test_query,
    k=3,
)

print(f"\nFound {len(results)} results for query: '{test_query}'")
for i, res in enumerate(results, 1):
    print(f"\n--- Result {i} ---")
    print(f"Content preview: {res.page_content[:200]}...")
    print(f"Metadata: {res.metadata}")

# Initialize LLM for RAG
print("\nInitializing LLM for RAG...")
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0,
    max_tokens=None,
    timeout=None,
    max_retries=2,
)

# Define chat prompt template
template = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful AI assistant specialized in contract analysis. Use the provided context to answer questions about contracts accurately and concisely."),
    ("human", "Context: {context}\n\nQuestion: {question}\n\nAnswer:"),
])

# Test RAG pipeline
print("\nTesting RAG pipeline...")
if results:
    context_text = "\n\n".join([doc.page_content[:500] for doc in results[:2]])
    test_question = "What is the main subject of this contract?"
    
    formatted_prompt = template.invoke({
        "context": context_text,
        "question": test_question
    })
    
    ai_response = llm.invoke(formatted_prompt)
    print(f"\nQuestion: {test_question}")
    print(f"Answer: {ai_response.content}")

print("\n" + "="*50)
print("Vector database training completed!")
print("="*50)
print("\nNext steps for RAGAS evaluation:")
print("1. Prepare evaluation dataset with questions and ground truth answers")
print("2. Use ragas.evaluate() with your vector store and LLM")
print("3. Example metrics: faithfulness, answer_relevancy, context_precision, context_recall")

