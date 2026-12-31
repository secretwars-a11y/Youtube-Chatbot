"""Step 3 (augmentation), Step 4 (generation) and chaining"""
from operator import itemgetter

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(model='gpt-4.1-mini', temperature=0.2)
parser = StrOutputParser()

prompt = PromptTemplate(
    template = """
        You are a helpful assistant.
        Answer only from the provided transcript context.
        If the provided context is insufficient, just say you don't know.
        Use the conversation so far to understand follow-up questions.

        {context}

        Conversation so far:
        {chat_history}

        Question: {question}
    """,
    input_variables = ['context', 'chat_history', 'question']
)

# A follow-up like "why did he say that?" retrieves poorly on its own,
# so it is first rewritten into a question that makes sense by itself.
rewrite_prompt = PromptTemplate(
    template = """
        Rewrite the follow-up question so it can be understood without the conversation.
        Return only the rewritten question. If it is already clear, return it unchanged.

        Conversation:
        {chat_history}

        Follow-up question: {question}
    """,
    input_variables = ['chat_history', 'question']
)

rewrite_chain = rewrite_prompt | llm | parser


def search_query(inputs):
    if not inputs['chat_history']:
        return inputs['question']
    return rewrite_chain.invoke(inputs)


def format_docs(document):
    context_text = "\n\n".join(doc.page_content for doc in document)
    return context_text


def build_chain(retriever):
    """Takes {'question': str, 'chat_history': str} and produces the answer text."""
    parallel_chain = RunnableParallel({
        'context' : RunnableLambda(search_query) | retriever | RunnableLambda(format_docs),
        'question' : itemgetter('question'),
        'chat_history' : itemgetter('chat_history')
    })

    return parallel_chain | prompt | llm | parser
