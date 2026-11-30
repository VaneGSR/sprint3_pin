from shutil import copytree

from app import BASE, app


def export_site(publish_dir):
    routes = {
        "/": "index.html",
        "/health": "health.json",
        "/descargas/Reporte_Sprint_III_PIN.docx": "descargas/Reporte_Sprint_III_PIN.docx",
        "/descargas/Guion_Exposicion_6_Integrantes.pdf": "descargas/Guion_Exposicion_6_Integrantes.pdf",
    }
    client = app.test_client()
    for route, filename in routes.items():
        with client.get(route) as response:
            if response.status_code != 200:
                raise RuntimeError(f"Cannot export {route}: {response.status}")
            destination = publish_dir / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(response.get_data())

    copytree(BASE / "static", publish_dir / "static", dirs_exist_ok=True)


if __name__ == "__main__":
    export_site(BASE / "dist")
