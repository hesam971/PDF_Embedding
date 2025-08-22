from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_pymongo import PyMongo
from marshmallow import Schema, fields
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient, models
import uuid
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173"])
app.config["MONGO_URI"] = "" # mongo configuration
mongo = PyMongo(app)

# Import necessary libraries
text_splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=20)
# Initialize HuggingFace embeddings model
embeddings_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-mpnet-base-v2")

# Define the schema for validation
class UserSchema(Schema):
    title = fields.Str(required=True)
    file_name = fields.Str(required=True)

user_schema = UserSchema()
""""
# Initialize Qdrant client
client = QdrantClient(url="http://localhost:6333")
client.create_collection(
    collection_name="embedd_pdf",
    vectors_config=models.VectorParams(size=768, distance=models.Distance.COSINE),
)
"""
search_embed = embeddings_model.embed_query("SEYEDHESAM BOUTORABI")
client = QdrantClient(url="http://localhost:6333")
user_value = client.query_points(
   collection_name="embedd_pdf",
   query=search_embed,
    limit=3,
)
ollama_text = ""
for answer in user_value.points:
    ollama_text += answer.payload['text']

# Initialize the LLM with Ollama
llm = ChatOpenAI(
    model="llama3.1-8b-chinese-chat",
    base_url="http://127.0.0.1:1234/v1",
    api_key="none",
    temperature=0,
)

# Create a chat prompt template
# You are an assistant for question-answering tasks. Use the following pieces of retrieved context to answer the question.
# If you don't know the answer, just say that you don't know. Use three sentences maximum and keep the answer concise.
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful assistant and you give information about people from {input_language}."
            " and use this format to show us the user value {information_type}. ",
        ),
        ("human", "{input}"),
    ]
)

chain = prompt | llm
answer = chain.invoke(
    {
        "input_language": ollama_text,
        "input": "SEYEDHESAM BOUTORABI",
        "information_type": "{name: his name, age: his age }",
    }
)

print(answer.content)


@app.route("/")
def hello_world():
    return "<p>Hello, World!</p>"

@app.route("/uploadPdf", methods=["POST"])
def upload_user_pdf():
    # Generate a random UUID

    data = request.files
    read_file = data['file']
    reader = PdfReader(read_file.stream)
    text_pages = ""

    for page in reader.pages:
        text_pages += page.extract_text() + "\n"

    # Split the PDF text
    texts = text_splitter.split_text(text_pages)
    for text in texts:
        custom_id = str(uuid.uuid4())
        embeddings = embeddings_model.embed_query(text)

        client.upsert(
            collection_name="embedd_pdf",
            points=[
                models.PointStruct(
                    id=custom_id,
                    payload={
                        "text": text,
                    },
                    vector=embeddings,
                ),
            ],
        )

    get_user_data = {
        "title": data['file'].filename,
        "file_name": data['file'].filename
    }
    user_data = user_schema.load(get_user_data)

    # Insert into MongoDB
    result = mongo.db.embedd.insert_one(user_data)
    print(result)
    return jsonify({"message": "PDF data received successfully!"})



