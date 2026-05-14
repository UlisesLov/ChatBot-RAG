"""
api.py — Backend FastAPI del Chatbot RAG
Sirve el endpoint de chat que busca en ChromaDB y genera
respuestas con Ollama qwen2.5:14b.
"""

import os
import time
from contextlib import asynccontextmanager
import chromadb
import ollama
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ─── Configuración ──────────────────────────────────────────────────
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "plan_estatal"
EMBEDDING_MODEL = "nomic-embed-text"
LLM_MODEL = "qwen2.5:14b"
TOP_K = 5  # Número de chunks relevantes a recuperar


# ─── Estado global ──────────────────────────────────────────────────
db_client = None
collection = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa ChromaDB al arrancar."""
    global db_client, collection
    print("🔗 Conectando a ChromaDB local...")
    db_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = db_client.get_collection(COLLECTION_NAME)
    total = collection.count()
    print(f" ChromaDB conectado — {total} chunks cargados")
    print(f" Modelo LLM: {LLM_MODEL}")
    print(f" Modelo Embeddings: {EMBEDDING_MODEL}")
    print(f"\n API lista en http://localhost:8000")
    print(f" Docs en http://localhost:8000/docs\n")
    yield
    print("  Servidor detenido")


# ─── App FastAPI ────────────────────────────────────────────────────
app = FastAPI(
    title="Chatbot Plan Estatal de Desarrollo",
    description="API RAG para consultar el Plan Estatal de Desarrollo 2022-2028 de Hidalgo",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Modelos Pydantic ───────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []


class Source(BaseModel):
    pagina: int
    tema: str
    extracto: str


class ChatResponse(BaseModel):
    response: str
    sources: list[Source]
    model: str
    time_seconds: float


# ─── Funciones RAG ──────────────────────────────────────────────────
def retrieve_context(query: str, top_k: int = TOP_K) -> tuple[str, list[Source]]:
    """Busca los chunks más relevantes en ChromaDB."""
    # Generar embedding de la pregunta
    query_embedding = ollama.embed(model=EMBEDDING_MODEL, input=query)['embeddings'][0]

    # Buscar en ChromaDB
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    # Construir contexto y fuentes
    context_parts = []
    sources = []
    seen_pages = set()

    for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
        pagina = meta.get('pagina', 0)
        tema = meta.get('tema', '')

        context_parts.append(f"[Página {pagina} — {tema}]\n{doc}")

        if pagina not in seen_pages:
            sources.append(Source(
                pagina=pagina,
                tema=tema,
                extracto=doc[:200] + "..." if len(doc) > 200 else doc
            ))
            seen_pages.add(pagina)

    context = "\n\n---\n\n".join(context_parts)
    return context, sources


def generate_response(query: str, context: str, history: list[dict]) -> str:
    """Genera respuesta con Ollama usando contexto RAG."""

    system_prompt = """Eres un asistente virtual especializado en el Plan Estatal de Desarrollo 2022-2028 del Estado de Hidalgo, México.

FUENTES DE CONOCIMIENTO DISPONIBLES:
Tienes acceso a información de tres documentos oficiales:
  1. Plan Estatal de Desarrollo 2022-2028 (documento principal)
  2. Guía de Actualización de Programas Sectoriales y Especiales
  3. Lineamientos del Plan Estatal de Desarrollo

ESTRUCTURA DEL PLAN — REFERENCIA OBLIGATORIA:
El Plan Estatal de Desarrollo contiene 9 ejes estratégicos:
  Eje 1: Estado Planificado, Ordenado y Democrático
  Eje 2: Estado Eficiente y Disciplinado con sus Finanzas
  Eje 3: Estado Seguro y Justo
  Eje 4: Estado para el Bienestar de Todas y Todos y Fraterno con los Pueblos y Comunidades Indígenas
  Eje 5: Estado con Educación Humanista
  Eje 6: Estado Próspero y de Oportunidades
  Eje 7: Estado Orgulloso de su Cultura y Turismo
  Eje 8: Estado Conectado y con Infraestructura para el Desarrollo
  Eje 9: Estado Sustentable y Productivo

INSTRUCCIONES ESTRICTAS:
1. Responde ÚNICAMENTE con información del contexto proporcionado y la referencia de ejes anterior.
2. Si la información no está en el contexto, di: "No encontré información específica sobre eso en los documentos del Plan Estatal de Desarrollo."
3. Responde siempre en español.
4. Sé conciso pero completo.
5. Cuando cites información, menciona la fuente y página: "Según la página X del Plan Estatal..." o "De acuerdo con la Guía Sectorial, página X..."
6. Usa un tono institucional pero accesible.
7. No inventes datos, cifras ni programas que no estén en el contexto.
8. Cuando te pregunten por los ejes del plan, SIEMPRE menciona los 9 ejes listados arriba.
9. Cuando la pregunta se refiera a lineamientos, metodología o actualización de programas sectoriales, prioriza la información de la Guía Sectorial y los Lineamientos."""

    user_message = f"""Contexto del Plan Estatal de Desarrollo:
{context}

---

Pregunta del ciudadano: {query}

Responde basándote exclusivamente en el contexto anterior."""

    # Construir mensajes con historial
    messages = [{"role": "system", "content": system_prompt}]

    # Agregar historial reciente (máximo 6 mensajes)
    for msg in history[-6:]:
        messages.append({
            "role": msg.get("role", "user"),
            "content": msg.get("content", "")
        })

    messages.append({"role": "user", "content": user_message})

    # Llamar a Ollama
    response = ollama.chat(
        model=LLM_MODEL,
        messages=messages,
        options={
            "temperature": 0.3,
            "top_p": 0.9,
            "num_predict": 2048
        }
    )

    return response['message']['content']


# ─── Endpoints ──────────────────────────────────────────────────────
@app.get("/health")
async def health_check():
    """Health check del servicio."""
    total = collection.count() if collection else 0
    return {
        "status": "ok",
        "chunks_loaded": total,
        "llm_model": LLM_MODEL,
        "embedding_model": EMBEDDING_MODEL
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Endpoint principal del chatbot RAG."""
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Mensaje vacío")

    start = time.time()

    try:
        # 1. Recuperar contexto relevante
        context, sources = retrieve_context(request.message)

        # 2. Generar respuesta con LLM
        response_text = generate_response(
            query=request.message,
            context=context,
            history=request.history
        )

        elapsed = time.time() - start

        return ChatResponse(
            response=response_text,
            sources=sources,
            model=LLM_MODEL,
            time_seconds=round(elapsed, 2)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando respuesta: {str(e)}")


# ─── Main ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
