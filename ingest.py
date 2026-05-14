"""
ingest.py — Ingesta de JSONs del Plan Estatal de Desarrollo → ChromaDB
Carga los archivos JSON extraídos por OCR en una base de datos vectorial
para búsqueda semántica (RAG).
"""

import json
import os
import sys
import hashlib
from pathlib import Path

import chromadb
import ollama


# ─── Configuración ──────────────────────────────────────────────────
JSONS_DIR = os.path.join(os.path.dirname(__file__), "output")
GUIA_JSONS_DIR = os.path.join(os.path.dirname(__file__), "output_guia")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "plan_estatal"
EMBEDDING_MODEL = "nomic-embed-text"
CHUNK_SIZE = 500          # caracteres por chunk
CHUNK_OVERLAP = 80        # solapamiento entre chunks


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Divide texto en chunks respetando límites de párrafo cuando es posible.
    """
    if not text or len(text.strip()) < 30:
        return []

    # Dividir por párrafos primero
    paragraphs = [p.strip() for p in text.split('\n') if p.strip()]

    chunks = []
    current_chunk = ""

    for para in paragraphs:
        # Si agregar el párrafo excede el tamaño, guardar el chunk actual
        if len(current_chunk) + len(para) + 1 > chunk_size and current_chunk:
            chunks.append(current_chunk.strip())
            # Mantener solapamiento: últimos N caracteres
            if overlap > 0 and len(current_chunk) > overlap:
                current_chunk = current_chunk[-overlap:] + " " + para
            else:
                current_chunk = para
        else:
            current_chunk = (current_chunk + "\n" + para).strip()

    # Agregar el último chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    # Si algún chunk sigue siendo muy largo, dividirlo por oraciones
    final_chunks = []
    for chunk in chunks:
        if len(chunk) > chunk_size * 1.5:
            sentences = chunk.replace('. ', '.\n').split('\n')
            sub_chunk = ""
            for sent in sentences:
                if len(sub_chunk) + len(sent) + 1 > chunk_size and sub_chunk:
                    final_chunks.append(sub_chunk.strip())
                    sub_chunk = sent
                else:
                    sub_chunk = (sub_chunk + " " + sent).strip()
            if sub_chunk.strip():
                final_chunks.append(sub_chunk.strip())
        else:
            final_chunks.append(chunk)

    return final_chunks


def generate_embedding(text: str) -> list[float]:
    """Genera embedding usando Ollama."""
    response = ollama.embed(model=EMBEDDING_MODEL, input=text)
    return response['embeddings'][0]


def load_json_files(jsons_dir: str) -> list[dict]:
    """Carga todos los archivos JSON de páginas."""
    all_json = sorted(Path(jsons_dir).glob("*.json"))
    # Excluir archivos de resumen
    json_files = [f for f in all_json if not f.name.startswith("_")]
    pages = []

    for jf in json_files:
        try:
            with open(jf, 'r', encoding='utf-8') as f:
                data = json.load(f)
                pages.append(data)
        except Exception as e:
            print(f"  ⚠ Error leyendo {jf.name}: {e}")

    return pages


def ingest():
    """Proceso principal de ingesta."""
    print("=" * 60)
    print("📚 INGESTA DE PLAN ESTATAL + GUÍAS → CHROMADB")
    print("=" * 60)

    # ─── Validar que existan los JSONs ───────────────────────────
    if not os.path.exists(JSONS_DIR):
        print(f" Directorio no encontrado: {JSONS_DIR}")
        sys.exit(1)

    pages = load_json_files(JSONS_DIR)
    print(f"\n📄 Plan Estatal: {len(pages)} páginas encontradas")

    # ─── Cargar JSONs de guías si existen ────────────────────────
    guia_pages = []
    if os.path.exists(GUIA_JSONS_DIR):
        guia_pages = load_json_files(GUIA_JSONS_DIR)
        print(f"📄 Guías/Lineamientos: {len(guia_pages)} páginas encontradas")
        pages.extend(guia_pages)
    else:
        print(f"⚠  Directorio de guías no encontrado: {GUIA_JSONS_DIR}")
        print(f"   Ejecuta: python 2OCR_guia.py")

    print(f"\n📊 Total combinado: {len(pages)} páginas")

    if not pages:
        print("No se encontraron archivos JSON")
        sys.exit(1)

    # ─── Verificar Ollama ────────────────────────────────────────
    print(f"\nVerificando modelo de embeddings ({EMBEDDING_MODEL})...")
    try:
        test_emb = generate_embedding("test")
        print(f"   Modelo listo (dimensión: {len(test_emb)})")
    except Exception as e:
        print(f"   Error con Ollama: {e}")
        print(f"   Ejecuta: ollama pull {EMBEDDING_MODEL}")
        sys.exit(1)

    # ─── Inicializar ChromaDB ────────────────────────────────────
    print(f"\n Inicializando ChromaDB local...")
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Borrar colección si existe para recrearla limpia
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"    Colección anterior eliminada")
    except:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "Plan Estatal de Desarrollo 2022-2028 de Hidalgo + Guías"}
    )
    print(f"    Colección '{COLLECTION_NAME}' creada")

    # ─── Procesar cada página ────────────────────────────────────
    total_chunks = 0
    errores = 0

    print(f"\n Procesando páginas...\n")

    # Acumular lotes para inserción batch
    batch_ids = []
    batch_embeddings = []
    batch_documents = []
    batch_metadatas = []
    BATCH_SIZE = 50  # Insertar cada 50 chunks

    for page_data in pages:
        page_num = page_data.get('pagina', 0)
        tema = page_data.get('tema_principal', '')
        texto = page_data.get('texto_completo', '') or page_data.get('texto_extraido_completo', '')
        puntos = page_data.get('puntos_clave', [])
        fuente_doc = page_data.get('fuente', 'Plan Estatal de Desarrollo 2022-2028')
        datos_tabla = page_data.get('datos_estadisticos_o_tablas', '')

        # Normalizar tipos: a veces el OCR devuelve listas en vez de strings
        if isinstance(texto, list):
            texto = "\n".join(str(t) for t in texto)
        if isinstance(datos_tabla, list):
            datos_tabla = "\n".join(str(t) for t in datos_tabla)
        texto = str(texto) if texto else ""
        datos_tabla = str(datos_tabla) if datos_tabla else ""

        if not texto or len(texto.strip()) < 30:
            print(f"   ⏭  Página {page_num}: sin texto suficiente, omitida")
            continue

        # Crear chunks del texto principal
        chunks = chunk_text(texto)

        # Si hay puntos clave, agregarlos como un chunk adicional
        if puntos and isinstance(puntos, list) and len(puntos) > 0:
            puntos_text = f"Tema: {tema}\nPuntos clave: " + "; ".join(str(p) for p in puntos)
            chunks.append(puntos_text)

        # Si hay datos de tablas, agregarlos como chunk
        if datos_tabla and isinstance(datos_tabla, str) and len(datos_tabla) > 20:
            chunks.append(f"Tema: {tema}\nDatos estadísticos: {datos_tabla}")

        page_chunk_count = 0
        for i, chunk in enumerate(chunks):
            chunk_id = hashlib.md5(f"{fuente_doc}_p{page_num}_c{i}_{chunk[:50]}".encode()).hexdigest()

            try:
                embedding = generate_embedding(chunk)

                batch_ids.append(chunk_id)
                batch_embeddings.append(embedding)
                batch_documents.append(chunk)
                batch_metadatas.append({
                    "pagina": page_num,
                    "tema": tema[:200] if tema else "",
                    "chunk_index": i,
                    "total_chunks_pagina": len(chunks),
                    "fuente": fuente_doc
                })
                page_chunk_count += 1

                # Insertar batch cuando se acumule suficiente
                if len(batch_ids) >= BATCH_SIZE:
                    collection.add(
                        ids=batch_ids,
                        embeddings=batch_embeddings,
                        documents=batch_documents,
                        metadatas=batch_metadatas
                    )
                    total_chunks += len(batch_ids)
                    batch_ids, batch_embeddings, batch_documents, batch_metadatas = [], [], [], []

            except Exception as e:
                print(f"   ⚠ Error en página {page_num}, chunk {i}: {e}")
                errores += 1

        bar = "█" * min(page_chunk_count, 20)
        print(f"   Página {page_num:>3d} → {page_chunk_count:>2d} chunks {bar}")

    # Insertar chunks restantes del último batch
    if batch_ids:
        try:
            collection.add(
                ids=batch_ids,
                embeddings=batch_embeddings,
                documents=batch_documents,
                metadatas=batch_metadatas
            )
            total_chunks += len(batch_ids)
        except Exception as e:
            print(f"   ⚠ Error insertando batch final: {e}")
            errores += len(batch_ids)

    # ─── Resumen ─────────────────────────────────────────────────
    print(f"\n{'=' * 60}")
    print(f" INGESTA COMPLETADA")
    print(f"{'=' * 60}")
    print(f"   Páginas procesadas: {len(pages)}")
    print(f"   Chunks totales:     {total_chunks}")
    print(f"   Errores:            {errores}")
    print(f"   Base de datos:      {CHROMA_DIR}")
    print(f"   Colección:          {COLLECTION_NAME}")
    print(f"{'=' * 60}")

    # Hacer una búsqueda de prueba
    try:
        print(f"\n Prueba de búsqueda: '¿Cuáles son los ejes del plan estatal?'")
        test_q = generate_embedding("¿Cuáles son los ejes del plan estatal?")
        results = collection.query(query_embeddings=[test_q], n_results=3)

        for i, (doc, meta) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            fuente = meta.get('fuente', 'N/A')
            print(f"\n   Resultado {i+1} (página {meta['pagina']} — {fuente}):")
            print(f"   {doc[:150]}...")
    except Exception as e:
        print(f"\n   ⚠ Error en prueba de búsqueda: {e}")

    print(f"\n ¡Listo! Ahora ejecuta: python api.py")


if __name__ == "__main__":
    ingest()
