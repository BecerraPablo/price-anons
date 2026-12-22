"""
Completa el historial hacia atrás con el espejo público: un paquete por semana,
desde el más nuevo al más viejo, hasta INICIO. Procesa POR_CORRIDA paquetes por vez
para no cargar el espejo; el avance queda en docs/data/historial-previo.json.

Solo completa productos que ya están en historial.json.
"""
import json
import os
import shutil
import sys
import tempfile
import time
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actualizar as A  # noqa: E402

INICIO = "2024-08-19"           # primer paquete del espejo
DIARIO_DESDE = "2026-10-15"     # desde acá el historial es diario
POR_CORRIDA = int(os.environ.get("POR_CORRIDA") or "5")
PAUSA = 20
HIST = os.path.join(A.DATA_DIR, "historial.json")
ESTADO = os.path.join(A.DATA_DIR, "historial-previo.json")


def leer(ruta, defecto):
    if not os.path.exists(ruta):
        return defecto
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar(ruta, datos):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))


def menos(fecha, dias):
    return (date.fromisoformat(fecha) - timedelta(days=dias)).isoformat()


def anteponer(hist, productos, fecha):
    """agrega al principio de cada serie el precio de una fecha más vieja"""
    n = 0
    for p in productos:
        serie = hist.get(f"{p['s']}-{p['e']}")
        if not serie or serie[0][0] <= fecha:
            continue
        if serie[0][1] == p["p"]:
            serie[0][0] = fecha      # mismo precio: ya regía desde antes
        else:
            serie.insert(0, [fecha, p["p"]])
            n += 1
    return n


def link_de(indice, fecha):
    for r in indice.get(fecha, []):
        l = r.get("link") or ""
        if l.endswith(".tar.zst") and "mayorista" not in l.lower() and not r.get("warnings"):
            return l
    return None


def bajar(link):
    import subprocess
    tmp = tempfile.mkdtemp(prefix="prev-")
    try:
        archivo, carpeta = os.path.join(tmp, "p.tar.zst"), os.path.join(tmp, "p")
        os.makedirs(carpeta)
        A.descargar(link, archivo)
        r = subprocess.run(["bash", "-o", "pipefail", "-c", 'zstd -d --long=31 -c "$1" | tar -x -C "$2"', "_", archivo, carpeta])
        if r.returncode:
            raise ValueError("no se pudo descomprimir")
        res = A.recorrer_carpeta(carpeta, tmp)
        if not res or len(res[1]) < 500:
            raise ValueError("sin datos suficientes de la sucursal")
        return res[1]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    est = leer(ESTADO, {"hasta": DIARIO_DESDE, "hechas": [], "fallas": []})
    if est.get("completo"):
        print("El historial previo ya está completo.")
        return
    indice = json.loads(A.curl(["--connect-timeout", "20", "--max-time", "60", A.ESPEJO_INDICE], intentos=3, espera=10))
    hist = leer(HIST, {})
    for vuelta in range(POR_CORRIDA):
        objetivo = menos(est["hasta"], 7)
        if objetivo < INICIO:
            est["completo"] = True
            print("Historial previo completo.")
            break
        # el día justo o, si falta o falla, alguno de los anteriores de esa semana
        candidatos = [f for f in (menos(objetivo, i) for i in range(7)) if f >= INICIO and link_de(indice, f)][:3]
        est["hasta"] = objetivo
        for f in candidatos:
            print(f"== {f}", flush=True)
            try:
                productos = bajar(link_de(indice, f))
            except ConnectionError as e:
                print(f"  el espejo no responde ({e}); sigo en la próxima corrida")
                est["hasta"] = menos(objetivo, -7)
                guardar(ESTADO, est)
                return
            except (Exception, SystemExit) as e:
                print(f"  falló: {e}", flush=True)
                est["fallas"].append(f)
                continue
            print(f"  {anteponer(hist, productos, f)} precios distintos agregados", flush=True)
            est["hechas"].append(f)
            est["hasta"] = f
            break
        guardar(HIST, hist)
        guardar(ESTADO, est)
        time.sleep(PAUSA)
    guardar(ESTADO, est)
    print(f"Llega hasta {est['hechas'][-1] if est['hechas'] else '-'} · {len(est['hechas'])} semanas · fallas: {len(est['fallas'])}")


if __name__ == "__main__":
    main()
