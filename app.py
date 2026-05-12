"""
Main FastAPI application for LLM Code Deployment Project
Receives task requests, generates code with LLM, deploys to GitHub, notifies evaluation API
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv
import logging

from llm_generator import generate_app_code, generate_readme
from github_deployer import deploy_to_github
from notifier import notify_evaluation_api

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="LLM Code Deployment API")

# Request validation schemas
class Attachment(BaseModel):
    name: str
    url: str  # data URI format

class TaskRequest(BaseModel):
    email: str
    secret: str
    task: str
    round: int
    nonce: str
    brief: str
    checks: List[str]
    evaluation_url: str
    attachments: Optional[List[Attachment]] = []

class TaskResponse(BaseModel):
    status: str
    message: str

# Background task processor
async def process_task(request: TaskRequest):
    """
    Orchestrates the entire generation, deployment, and notification lifecycle.
    Runs silently in the background while the user thinks we're just really fast.
    """
    try:
        logger.info(f"Processing task: {request.task}, Round: {request.round}")
        
        logger.info("Generating code with LLM...")
        code_files = generate_app_code(
            brief=request.brief,
            checks=request.checks,
            attachments=request.attachments
        )
        
        github_username = os.getenv("GITHUB_USERNAME", "username")
        expected_pages_url = f"https://{github_username}.github.io/{request.task}/"
        
        readme_content = generate_readme(
            task_name=request.task,
            brief=request.brief,
            checks=request.checks,
            pages_url=expected_pages_url
        )
        
        logger.info("✓ Code generation complete")
        
        logger.info("Deploying to GitHub...")
        repo_url, commit_sha, pages_url = deploy_to_github(
            task_name=request.task,
            code_files=code_files,
            readme_content=readme_content,
            round_num=request.round
        )
        
        logger.info(f"✓ Deployed to GitHub: {repo_url}")
        logger.info(f"✓ Pages URL: {pages_url}")
        
        logger.info("Notifying evaluation API...")
        success = notify_evaluation_api(
            evaluation_url=request.evaluation_url,
            email=request.email,
            task=request.task,
            round=request.round,
            nonce=request.nonce,
            repo_url=repo_url,
            commit_sha=commit_sha,
            pages_url=pages_url
        )
        
        if success:
            logger.info("✓ Evaluation API notified successfully")
        else:
            logger.error("✗ Failed to notify evaluation API")
            
    except Exception as e:
        logger.error(f"✗ Error processing task: {str(e)}")
        raise

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "message": "LLM Code Deployment API is running",
        "endpoints": {
            "build": "/build (POST)"
        }
    }

@app.post("/build", response_model=TaskResponse)
async def build_app(request: TaskRequest, background_tasks: BackgroundTasks):
    """
    Ingests the build request, authenticates it, and tosses it to the background queue.
    """
    if request.secret != os.getenv("MY_SECRET"):
        logger.warning(f"Invalid secret attempt for task: {request.task}")
        raise HTTPException(status_code=401, detail="Invalid secret")
    
    logger.info(f"✓ Secret verified for task: {request.task}")
    
    background_tasks.add_task(process_task, request)
    
    return TaskResponse(
        status="accepted",
        message=f"Task {request.task} accepted and processing in background"
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
