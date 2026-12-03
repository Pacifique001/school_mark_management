from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.errors import AppException

# Import module routers
from app.modules.auth.router import router as auth_router
from app.modules.users_roles.router import router as users_roles_router
from app.modules.academic.router import router as academic_router
from app.modules.templates.router import router as templates_router
from app.modules.settings.router import router as settings_router
from app.modules.audit.router import router as audit_router
from app.modules.students.router import router as students_router
from app.modules.teachers.router import router as teachers_router
from app.modules.enrollment.router import router as enrollment_router
from app.modules.assignments.router import router as assignments_router
from app.modules.imports.router import router as imports_router
from app.modules.assessments.router import router as assessments_router
from app.modules.marks.router import router as marks_router
from app.modules.test_pool.router import router as test_pool_router
from app.modules.selections.router import router as selections_router
from app.modules.grading.router import router as grading_router
from app.modules.results.router import router as results_router
from app.modules.reports.router import router as reports_router
from app.modules.workflow.router import router as workflow_router
from app.modules.discipline.router import router as discipline_router
from app.modules.notifications.router import router as notifications_router
from app.modules.analytics.router import router as analytics_router
from app.modules.neon_services.router import router as neon_services_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS Middleware
origins = [
    "http://localhost",
    "http://localhost:5173",
    "http://localhost:8000",
    "http://127.0.0.1:5173",
    "https://school-mark-management-phi.vercel.app/",
]
if settings.CORS_ORIGINS:
    origins.extend([o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"^https://.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "details": exc.details},
    )


# Health check endpoint
@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "school_code": settings.SCHOOL_CODE,
        "school_name": settings.SCHOOL_NAME,
        "academic_year": settings.ACADEMIC_YEAR,
        "version": "0.1.0",
    }


# Include Routers under /api/v1
api_v1_prefix = "/api/v1"
app.include_router(auth_router, prefix=api_v1_prefix)
app.include_router(users_roles_router, prefix=api_v1_prefix)
app.include_router(academic_router, prefix=api_v1_prefix)
app.include_router(templates_router, prefix=api_v1_prefix)
app.include_router(settings_router, prefix=api_v1_prefix)
app.include_router(audit_router, prefix=api_v1_prefix)
app.include_router(students_router, prefix=api_v1_prefix)
app.include_router(teachers_router, prefix=api_v1_prefix)
app.include_router(enrollment_router, prefix=api_v1_prefix)
app.include_router(assignments_router, prefix=api_v1_prefix)
app.include_router(imports_router, prefix=api_v1_prefix)
app.include_router(assessments_router, prefix=api_v1_prefix)
app.include_router(marks_router, prefix=api_v1_prefix)
app.include_router(test_pool_router, prefix=api_v1_prefix)
app.include_router(selections_router, prefix=api_v1_prefix)
app.include_router(grading_router, prefix=api_v1_prefix)
app.include_router(results_router, prefix=api_v1_prefix)
app.include_router(reports_router, prefix=api_v1_prefix)
app.include_router(workflow_router, prefix=api_v1_prefix)
app.include_router(discipline_router, prefix=api_v1_prefix)
app.include_router(notifications_router, prefix=api_v1_prefix)
app.include_router(analytics_router, prefix=api_v1_prefix)
app.include_router(neon_services_router, prefix=api_v1_prefix)
