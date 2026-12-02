import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from concat_client import Concat

PORT  = int(os.environ.get("CONCAT_PORT", 7420))
TOKEN = os.environ.get("CONCAT_API_TOKEN", "")

mcp = FastMCP("concat")

_api: Concat | None = None

def get_api() -> Concat:
    global _api
    if _api is None:
        if not TOKEN:
            raise RuntimeError("CONCAT_API_TOKEN no esta definido")
        try:
            _api = Concat(port=PORT, token=TOKEN)
        except ConnectionRefusedError:
            raise RuntimeError(
                f"No se pudo conectar a Concat en el puerto {PORT}. "
                "Asegurate de que Concat este abierto y Remote Control este activado "
                "en Settings > Remote."
            )
    return _api


@mcp.tool()
def version() -> dict:
    """Version y capacidades de este servidor Concat."""
    return get_api().call("version")


@mcp.tool()
def project_list() -> list:
    """Lista los proyectos recientes con sus rutas, resoluciones y fechas de apertura."""
    return get_api().call("project.list")


@mcp.tool()
def project_open(path: str) -> dict:
    """Abre una carpeta de proyecto y devuelve el EditorView completo (tracks, clips, media)."""
    return get_api().call("project.open", path=path)


@mcp.tool()
def project_create(location: str, name: str, width: int = 1080, height: int = 1920, fps: int = 30) -> dict:
    """Crea una carpeta de proyecto en `location` con el nombre `name` (default vertical 1080x1920 30fps para Reels/Shorts) y lo abre."""
    video = {"width": width, "height": height, "rateNum": fps, "rateDen": 1}
    return get_api().call("project.create", location=location, name=name, video=video)


@mcp.tool()
def project_close(path: str, save: bool = True) -> dict:
    """Cierra el proyecto abierto guardando los cambios por defecto."""
    return get_api().call("project.close", path=path, save=save)


@mcp.tool()
def project_get(path: str) -> dict:
    """Devuelve el estado completo del proyecto: settings (ancho, alto, fps), timelines, tracks (T1-T4), clips con sus ids (c...), inicio, duracion, volumen, y media bin (m...)."""
    return get_api().call("project.get", path=path)


@mcp.tool()
def project_save(path: str) -> dict:
    """Guarda el documento del proyecto (concat.json) en disco."""
    return get_api().call("project.save", path=path)


@mcp.tool()
def project_set_video(path: str, width: int, height: int, rate_num: int = 30, rate_den: int = 1) -> dict:
    """Cambia la resolucion y tasa de cuadros del proyecto (ej: 1080x1920 para Reels, 1920x1080 para horizontal)."""
    video = {"width": width, "height": height, "rateNum": rate_num, "rateDen": rate_den}
    return get_api().call("project.setVideo", path=path, video=video)


MEDIA_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif",
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v",
    ".mp3", ".wav", ".aac", ".m4a", ".ogg", ".flac",
}

@mcp.tool()
def folder_list(folder: str) -> dict:
    """Lista todos los archivos multimedia (imágenes, videos, audio) dentro de una carpeta del sistema de archivos local.
    Devuelve sus rutas absolutas, extensiones y tamaños. Úsalo antes de media_probe o media_import para descubrir los nombres exactos de los archivos."""
    p = Path(folder)
    if not p.exists():
        return {"error": f"La carpeta no existe: {folder}"}
    if not p.is_dir():
        return {"error": f"La ruta no es una carpeta: {folder}"}

    all_files = []
    media_files = []
    for f in sorted(p.iterdir()):
        entry = {"name": f.name, "path": str(f), "is_dir": f.is_dir()}
        if f.is_file():
            entry["size_bytes"] = f.stat().st_size
            entry["extension"] = f.suffix.lower()
        all_files.append(entry)
        if f.is_file() and f.suffix.lower() in MEDIA_EXTENSIONS:
            media_files.append(entry)

    return {
        "folder": str(p.resolve()),
        "total_entries": len(all_files),
        "all_entries": all_files,
        "media_files": media_files,
    }


@mcp.tool()
def media_probe(path: str) -> dict:
    """Inspecciona un archivo multimedia en disco (duracion, resolucion, fps, pistas de audio) sin importar."""
    return get_api().call("media.probe", path=path)



@mcp.tool()
def media_import(path: str, file: str) -> dict:
    """Analiza un archivo multimedia y lo agrega al bin del proyecto, devolviendo su mediaId ('m...')."""
    return get_api().call("media.import", path=path, file=file)


@mcp.tool()
def edit_apply(path: str, command: dict) -> dict:
    """Aplica un comando de edicion o lote (batch). Ejemplos:
    - Agregar clip: {"op": "addClip", "mediaId": "m1", "trackId": "T1", "start": 0}
    - Agregar clip en pista libre: {"op": "addClipAtFirstFree", "mediaId": "m1", "start": 0}
    - Agregar texto/subtitulo: {"op": "addTextClip", "start": 0, "duration": 4.0, "style": {"content": "Texto"}}
    - Cortar clip: {"op": "splitClips", "clipIds": ["c1"], "time": 3.5}
    - Recortar borde: {"op": "trimClip", "clipId": "c1", "edge": "start"|"end", "delta": -1.5, "ripple": True}
    - Mover clips: {"op": "moveClips", "moves": [{"clipId": "c1", "start": 0, "trackId": "T1"}]}
    - Eliminar clips: {"op": "removeClips", "clipIds": ["c1"], "ripple": True}
    - Modificar clip (volumen, fade): {"op": "updateClip", "clipId": "c1", "patch": {"volume": 0.8, "fadeIn": 0.5, "fadeOut": 0.5}}
    - Transformar clip: {"op": "setClipTransform", "clipId": "c1", "scale": 1.1, "rotation": 0}
    - Cambiar velocidad: {"op": "setClipSpeed", "clipId": "c1", "speed": 1.5}
    - Quitar fondo: {"op": "setClipCutout", "clipId": "c1", "cutout": {"mode": "auto"}}
    - Separar audio: {"op": "detachAudio", "clipId": "c1"}
    - Batch (varias operaciones atomicas): {"op": "batch", "commands": [...]}
    """
    return get_api().call("edit.apply", path=path, command=command)


@mcp.tool()
def edit_undo(path: str) -> dict:
    """Deshace la ultima edicion en el proyecto."""
    return get_api().call("edit.undo", path=path)


@mcp.tool()
def edit_redo(path: str) -> dict:
    """Rehace la ultima edicion deshecha."""
    return get_api().call("edit.redo", path=path)


@mcp.tool()
def catalogue_list(kind: str | None = None) -> list:
    """Lista los 123 paquetes de efectos, filtros y herramientas de audio disponibles en Concat."""
    return get_api().call("catalogue.list", **({"kind": kind} if kind else {}))


@mcp.tool()
def preview_frame(path: str, time: float, output: str | None = None) -> dict:
    """Genera una vista previa del fotograma en el segundo `time`."""
    params = {"path": path, "time": time}
    if output:
        params["output"] = output
    return get_api().call("preview.frame", **params)


@mcp.tool()
def export_run(path: str, output: str) -> dict:
    """Renderiza la timeline a un archivo de video (ej: .mp4) y espera hasta que termine la exportacion."""
    api = get_api()
    started = api.call("export.run", path=path, output=output)
    return api.wait_for_job(started["job"])["params"]


if __name__ == "__main__":
    mcp.run()
