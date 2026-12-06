"""SalesGenie AI API: Complete 6-module platform (Milestones 1–4)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings
from app.routers import analytics, conversations, crm, intelligence, leads, outreach, rbac, scoring
from app.utils.rbac import rbac_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run database migrations separately before startup (`alembic upgrade head`).
    yield


def create_app():
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version='2.0.0',
        description=(
            'AI-Powered Intelligent Sales Forecasting Platform (Modules 1–6: '
            'Lead Management, Lead Intelligence, AI Outreach, Lead Scoring, '
            'Conversation Intelligence & CRM, and Predictive Sales Analytics).'
        ),
        docs_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(BaseHTTPMiddleware, dispatch=rbac_middleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[x.strip() for x in settings.cors_origins.split(',')],
        allow_credentials=False,
        allow_methods=['GET', 'POST', 'PATCH', 'DELETE'],
        allow_headers=['*'],
    )

    # Modules 1–6 & RBAC
    app.include_router(leads.router)
    app.include_router(intelligence.router)
    app.include_router(outreach.router)
    app.include_router(scoring.router)
    app.include_router(crm.router)
    app.include_router(conversations.router)
    app.include_router(analytics.router)
    app.include_router(rbac.router)

    @app.get('/health', tags=['System'])
    def health():
        return {
            'status': 'ok',
            'application': settings.app_name,
            'version': '2.0.0',
            'active_modules': 6,
            'modules': [
                'lead_management',
                'lead_intelligence',
                'ai_outreach',
                'lead_scoring',
                'conversation_intelligence',
                'sales_analytics',
            ],
            'integrations': ['crm', 'salesforce', 'hubspot', 'conversations', 'analytics', 'rbac'],
        }

    @app.get('/docs', include_in_schema=False)
    def custom_swagger():
        html = get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title='SalesGenie AI - API Documentation',
        ).body.decode('utf-8')
        html = html.replace(
            '</head>',
            """
            <style>
                .swagger-ui .info .url { display: none !important; }
                .swagger-ui .info a[href$="/openapi.json"] { display: none !important; }
            </style>
            </head>
            """,
        )
        return HTMLResponse(content=html)

    return app


app = create_app()
