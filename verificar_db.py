"""Verificación rápida de ChromaDB — fuentes y búsquedas."""
import chromadb
import ollama

client = chromadb.PersistentClient(path="chroma_db")
col = client.get_collection("plan_estatal")

print(f"Total chunks en ChromaDB: {col.count()}\n")

# Contar por fuente
all_data = col.get(include=["metadatas"])
fuentes = {}
for meta in all_data["metadatas"]:
    f = meta.get("fuente", "Sin fuente")
    fuentes[f] = fuentes.get(f, 0) + 1

print("=" * 60)
print("FUENTES EN LA BASE DE DATOS")
print("=" * 60)
for fuente, count in fuentes.items():
    print(f"  ✓ {fuente}: {count} chunks")

# Pruebas de búsqueda
tests = [
    ("Lineamientos para planes municipales",
     "¿Cuáles son los lineamientos para la actualización de planes municipales?"),
    ("Programas sectoriales y especiales",
     "¿Cómo se actualizan los programas sectoriales y especiales?"),
    ("Ejes del plan estatal",
     "¿Cuáles son los ejes del plan estatal de desarrollo?"),
]

for title, query in tests:
    print(f"\n{'=' * 60}")
    print(f"PRUEBA: {title}")
    print("=" * 60)
    q = ollama.embed(model="nomic-embed-text", input=query)["embeddings"][0]
    results = col.query(query_embeddings=[q], n_results=3)
    for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
        src = meta.get("fuente", "?")
        pg = meta.get("pagina", "?")
        print(f"  [{i+1}] {src} — Pág {pg}")
        print(f"      {doc[:150]}...")
        print()
