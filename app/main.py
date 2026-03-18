from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.routes import lights

app = FastAPI(title="WiZ Lights API")

app.include_router(lights.router)


@app.get("/", response_class=HTMLResponse)
async def index():
    routes = []
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            methods = ", ".join(route.methods - {"HEAD", "OPTIONS"})
            if methods:
                routes.append((methods, route.path, route.name or ""))

    rows = ""
    for methods, path, name in sorted(routes, key=lambda r: r[1]):
        rows += f"""
        <tr>
            <td><code>{methods}</code></td>
            <td><a href="{path}"><code>{path}</code></a></td>
            <td>{name.replace("_", " ").title()}</td>
        </tr>"""

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>WiZ Lights API</title>
        <style>
            body {{ font-family: system-ui, sans-serif; max-width: 800px; margin: 40px auto; padding: 0 20px; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ text-align: left; padding: 8px 12px; border-bottom: 1px solid #ddd; }}
            th {{ background: #f5f5f5; }}
            a {{ color: #2563eb; }}
            code {{ background: #f0f0f0; padding: 2px 6px; border-radius: 3px; }}
        </style>
    </head>
    <body>
        <h1>WiZ Lights API</h1>
        <p>API docs: <a href="/docs">/docs</a></p>
        <h2>Endpoints</h2>
        <table>
            <tr><th>Method</th><th>Path</th><th>Description</th></tr>
            {rows}
        </table>
    </body>
    </html>
    """
