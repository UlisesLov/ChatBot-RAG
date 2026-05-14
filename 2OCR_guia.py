"""
2OCR_guia.py — Procesamiento OCR de los PDFs de Guía
Procesa los documentos complementarios del Plan Estatal de Desarrollo:
  - Guía Actualización Sectoriales y Especiales_vf.pdf
  - LINEAMIENTOS.pdf

Usa pdfplumber (texto nativo) como método principal, con Tesseract como fallback.
No requiere API key de Mistral.

Salida: output_guia/
"""

import json
import os
import re
import sys
import time
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict

try:
    import pdfplumber
except ImportError:
    print("Error: pdfplumber no instalado. Ejecuta: pip install pdfplumber")
    sys.exit(1)

try:
    import pytesseract
    from pdf2image import convert_from_path
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    HAS_TESSERACT = True
except ImportError:
    HAS_TESSERACT = False
    print("Aviso: Tesseract/pdf2image no disponible. Solo se usará pdfplumber.")


# ─── Configuración ──────────────────────────────────────────────────
GUIA_DIR = os.path.join(os.path.dirname(__file__), "guia")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output_guia")
CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache_guia")

# Mapeo de archivos a prefijos legibles
PDF_CONFIG = {
    "Guía Actualización Sectoriales y Especiales_vf.pdf": {
        "prefix": "guia_sectoriales",
        "fuente": "Guía de Actualización de Programas Sectoriales y Especiales",
        "tipo": "guia_sectorial"
    },
    "LINEAMIENTOS.pdf": {
        "prefix": "lineamientos",
        "fuente": "Lineamientos del Plan Estatal de Desarrollo",
        "tipo": "lineamientos"
    }
}


class GuiaProcessor:
    """Procesador de PDFs de guía usando pdfplumber + Tesseract fallback."""

    def __init__(self, output_dir: str = OUTPUT_DIR, cache_dir: str = CACHE_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)

        self.stats = {
            "total_paginas": 0,
            "pdfplumber": 0,
            "tesseract": 0,
            "sin_texto": 0,
            "desde_cache": 0,
            "errores": 0,
        }
        self.start_time = time.time()

    # ─── Caché ───────────────────────────────────────────────────────
    def _cache_key(self, pdf_path: str, page_num: int) -> str:
        """Genera clave de caché basada en archivo + página."""
        file_stat = os.stat(pdf_path)
        raw = f"{pdf_path}:{file_stat.st_size}:{file_stat.st_mtime}:{page_num}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _get_cache(self, key: str) -> Optional[Dict]:
        cache_file = self.cache_dir / f"{key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    self.stats["desde_cache"] += 1
                    return json.load(f)
            except Exception:
                pass
        return None

    def _save_cache(self, key: str, data: Dict):
        cache_file = self.cache_dir / f"{key}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  ⚠ Error guardando caché: {e}")

    # ─── Extracción de texto ─────────────────────────────────────────
    def extract_with_pdfplumber(self, pdf_path: str, page_num: int) -> Optional[str]:
        """Extrae texto nativo del PDF usando pdfplumber."""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                if page_num < 1 or page_num > len(pdf.pages):
                    return None
                page = pdf.pages[page_num - 1]
                text = page.extract_text()

                # También extraer tablas si las hay
                tables = page.extract_tables()
                if tables:
                    table_texts = []
                    for table in tables:
                        for row in table:
                            if row:
                                cleaned_row = [str(cell).strip() if cell else "" for cell in row]
                                table_texts.append(" | ".join(cleaned_row))
                    if table_texts:
                        table_str = "\n".join(table_texts)
                        if text:
                            text = text + "\n\n[TABLA]\n" + table_str
                        else:
                            text = "[TABLA]\n" + table_str

                if text and len(text.strip()) > 30:
                    return text.strip()
        except Exception as e:
            print(f"  ⚠ pdfplumber error página {page_num}: {e}")
        return None

    def extract_with_tesseract(self, pdf_path: str, page_num: int) -> Optional[str]:
        """Fallback: extrae texto con Tesseract OCR."""
        if not HAS_TESSERACT:
            return None
        try:
            images = convert_from_path(
                pdf_path, dpi=300,
                first_page=page_num, last_page=page_num
            )
            if not images:
                return None

            custom_config = r'--oem 3 --psm 6'
            text = pytesseract.image_to_string(images[0], lang='spa', config=custom_config)

            if text and len(text.strip()) > 30:
                return text.strip()
        except Exception as e:
            print(f"  ⚠ Tesseract error página {page_num}: {e}")
        return None

    # ─── Análisis de texto ───────────────────────────────────────────
    def analyze_text(self, text: str) -> Dict:
        """Analiza el texto extraído y estructura la información."""
        lines = [line.strip() for line in text.split("\n") if line.strip()]

        # Detectar tema principal (primera línea corta o título en mayúsculas)
        tema_principal = ""
        for line in lines[:5]:
            # Buscar líneas que parecen títulos
            if len(line) < 120 and (
                line.isupper() or
                line[0].isupper() and not line.endswith(".") or
                re.match(r'^(CAPÍTULO|SECCIÓN|ARTÍCULO|EJE|TEMA|LINEAMIENTO)', line, re.IGNORECASE)
            ):
                tema_principal = line
                break

        if not tema_principal and lines:
            tema_principal = lines[0][:120]

        # Extraer puntos clave (líneas con viñetas, números, o patrones de lista)
        puntos_clave = []
        for line in lines:
            if re.match(r'^[\s]*[•\-–—►▪◆○●]\s', line):
                puntos_clave.append(line.strip().lstrip("•-–—►▪◆○● "))
            elif re.match(r'^[\s]*[IVXivx]+[\.\)]\s', line):
                puntos_clave.append(line.strip())
            elif re.match(r'^[\s]*\d+[\.\)]\s', line):
                puntos_clave.append(line.strip())
            elif re.match(r'^[\s]*[a-z][\.\)]\s', line):
                puntos_clave.append(line.strip())

        # Extraer datos estadísticos (líneas con números/porcentajes)
        datos_estadisticos = []
        for line in lines:
            if re.search(r'\d+[\.,]?\d*\s*%', line) or \
               re.search(r'\$\s*[\d,]+', line) or \
               re.search(r'\d{1,3}(,\d{3})+', line) or \
               "[TABLA]" in line:
                datos_estadisticos.append(line.strip())

        return {
            "tema_principal": tema_principal,
            "texto_completo": text,  # SIEMPRE string
            "puntos_clave": puntos_clave[:20],  # Máximo 20 puntos
            "datos_estadisticos_o_tablas": "\n".join(datos_estadisticos) if datos_estadisticos else ""
        }

    # ─── Procesamiento de una página ─────────────────────────────────
    def process_page(self, pdf_path: str, page_num: int, config: Dict) -> Optional[Dict]:
        """Procesa una sola página del PDF."""

        # Verificar caché
        cache_key = self._cache_key(pdf_path, page_num)
        cached = self._get_cache(cache_key)
        if cached:
            print(f"  📦 Página {page_num}: desde caché")
            return cached

        # 1. Intentar pdfplumber (texto nativo)
        text = self.extract_with_pdfplumber(pdf_path, page_num)
        method = "pdfplumber"

        # 2. Fallback a Tesseract
        if not text:
            text = self.extract_with_tesseract(pdf_path, page_num)
            method = "tesseract"

        # 3. Sin texto
        if not text:
            print(f"  ⏭  Página {page_num}: sin texto extraíble")
            self.stats["sin_texto"] += 1
            return None

        # Analizar el texto
        datos = self.analyze_text(text)

        # Agregar metadatos
        datos["fuente"] = config["fuente"]
        datos["tipo_documento"] = config["tipo"]
        datos["pagina"] = page_num
        datos["procesado_con"] = method

        # Actualizar estadísticas
        self.stats[method] += 1

        # Guardar en caché
        self._save_cache(cache_key, datos)

        chars = len(datos["texto_completo"])
        print(f"  ✓ Página {page_num}: {chars} chars ({method})")

        return datos

    # ─── Procesamiento de un PDF completo ────────────────────────────
    def process_pdf(self, pdf_path: str, config: Dict) -> List[Dict]:
        """Procesa todas las páginas de un PDF."""
        print(f"\n{'='*60}")
        print(f"📄 {config['fuente']}")
        print(f"   Archivo: {os.path.basename(pdf_path)}")
        print(f"{'='*60}")

        # Obtener total de páginas
        try:
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
        except Exception as e:
            print(f"  ❌ Error abriendo PDF: {e}")
            return []

        print(f"   Total de páginas: {total_pages}\n")

        resultados = []
        prefix = config["prefix"]

        for page_num in range(1, total_pages + 1):
            datos = self.process_page(pdf_path, page_num, config)

            if datos:
                # Agregar metadata de procesamiento
                datos["metadata"] = {
                    "pagina": page_num,
                    "total_paginas": total_pages,
                    "archivo": os.path.basename(pdf_path),
                    "fuente": config["fuente"],
                    "fecha_procesamiento": datetime.now().isoformat()
                }

                # Guardar JSON
                json_file = self.output_dir / f"{prefix}_{page_num:03d}.json"
                with open(json_file, "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False, indent=2)

                resultados.append(datos)

            self.stats["total_paginas"] += 1

        print(f"\n   ✅ {len(resultados)}/{total_pages} páginas procesadas")
        return resultados

    # ─── Procesamiento principal ─────────────────────────────────────
    def run(self):
        """Procesa todos los PDFs de la carpeta guia/."""
        print("\n" + "="*70)
        print("📚 PROCESADOR OCR — DOCUMENTOS GUÍA DEL PLAN ESTATAL")
        print("="*70)
        print(f"   Directorio fuente: {GUIA_DIR}")
        print(f"   Directorio salida: {self.output_dir}")
        print(f"   Caché: {self.cache_dir}")
        print(f"   Método: pdfplumber (nativo) + Tesseract (fallback)")
        print("="*70)

        if not os.path.exists(GUIA_DIR):
            print(f"\n Directorio no encontrado: {GUIA_DIR}")
            sys.exit(1)

        all_results = []

        for filename, config in PDF_CONFIG.items():
            pdf_path = os.path.join(GUIA_DIR, filename)

            if not os.path.exists(pdf_path):
                print(f"\n⚠ Archivo no encontrado: {filename}")
                continue

            resultados = self.process_pdf(pdf_path, config)
            all_results.extend(resultados)

        # Generar resumen
        self._generate_summary(all_results)

        return all_results

    def _generate_summary(self, resultados: List[Dict]):
        """Genera resumen del procesamiento."""
        elapsed = time.time() - self.start_time

        summary = {
            "fecha": datetime.now().isoformat(),
            "tiempo_total_segundos": round(elapsed, 1),
            "estadisticas": self.stats,
            "documentos_procesados": list(PDF_CONFIG.keys()),
            "total_resultados": len(resultados),
            "por_fuente": {}
        }

        # Contar por fuente
        for config in PDF_CONFIG.values():
            fuente = config["fuente"]
            count = len([r for r in resultados if r.get("fuente") == fuente])
            summary["por_fuente"][fuente] = count

        # Guardar resumen
        summary_file = self.output_dir / "_resumen.json"
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        # Imprimir resumen
        print(f"\n{'='*60}")
        print("📊 RESUMEN DEL PROCESAMIENTO")
        print(f"{'='*60}")
        print(f"   Total páginas escaneadas: {self.stats['total_paginas']}")
        print(f"   Páginas con texto:        {len(resultados)}")
        print(f"   Con pdfplumber (nativo):   {self.stats['pdfplumber']}")
        print(f"   Con Tesseract (fallback):  {self.stats['tesseract']}")
        print(f"   Desde caché:              {self.stats['desde_cache']}")
        print(f"   Sin texto:                {self.stats['sin_texto']}")
        print(f"   Errores:                  {self.stats['errores']}")
        print(f"   Tiempo total:             {elapsed:.1f}s")
        print(f"\n   Salida: {self.output_dir}")
        for fuente, count in summary["por_fuente"].items():
            print(f"   • {fuente}: {count} páginas")
        print(f"{'='*60}")
        print(f"\n🚀 Siguiente paso: python ingest.py")


if __name__ == "__main__":
    processor = GuiaProcessor()
    processor.run()
