"""Steps 1b-1d (splitting, embeddings, vector store) and Step 2 (retrieval)"""
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings


def build_retriever(transcript):
    # Step-1b Indexing (Text Splitting)
    splitter = RecursiveCharacterTextSplitter(chunk_size = 1000, chunk_overlap = 200)
    chunks = splitter.create_documents([transcript])

    # Step-1c & 1d Indexing (Embedding generation & storing in vector store)
    embeddings = OpenAIEmbeddings(model='text-embedding-3-small')
    vectorstore = FAISS.from_documents(documents=chunks, embedding=embeddings)

    # Step 2 - Retrieval
    return vectorstore.as_retriever(search_type = 'similarity', search_kwargs = {"k": 4})
