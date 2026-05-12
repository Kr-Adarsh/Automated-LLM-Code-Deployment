

"""
GitHub repository automation
Creates/updates repositories, deploys to GitHub Pages
"""

from github import Github, Auth, GithubException, InputGitTreeElement
import os
import time
import logging
import requests

logger = logging.getLogger(__name__)

# To deploy the site on the git-pages

def enable_github_pages(repo_full_name, branch="main"):
    """
    Enable GitHub Pages for the repo via REST API
    """
    token = os.getenv("GITHUB_TOKEN")
    url = f"https://api.github.com/repos/{repo_full_name}/pages"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    payload = {
        "source": {
            "branch": branch,
            "path": "/"
        }
    }
    
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code in [201, 204]:
        logger.info("✓ GitHub Pages enabled via REST API")
    elif response.status_code == 422:
        logger.info("GitHub Pages already enabled or validation error")
    else:
        logger.warning(f"Failed to enable GitHub Pages: {response.status_code} {response.text}")


def deploy_to_github(task_name: str, code_files: dict, readme_content: str, round_num: int = 1) -> tuple[str, str, str]:
    """
    Complete GitHub deployment workflow
    
    Args:
        task_name: Unique task identifier (used as repo name)
        code_files: Dictionary containing 'html', 'css', and 'js' contents

        readme_content: README markdown content
        round_num: 1 for initial creation, 2 for updates
    
    Returns:
        Tuple of (repo_url, commit_sha, pages_url)
    """
    
    # Authenticate
    auth = Auth.Token(os.getenv("GITHUB_TOKEN"))
    g = Github(auth=auth)
    
    try:
        user = g.get_user()
        repo_name = f"{task_name}"
        
        logger.info(f"GitHub user: {user.login}")
        logger.info(f"Target repo: {repo_name}")
        
        if round_num == 1:
            logger.info("Creating new repository...")
            
            repo = user.create_repo(
                name=repo_name,
                private=False,
                auto_init=True,
                license_template="mit",
                description=f"LLM-generated application for task {task_name}"
            )
            
            logger.info(f"✓ Repository created: {repo.html_url}")
            time.sleep(4)
        else:
            logger.info("Updating existing repository...")
            repo = user.get_repo(repo_name)
            logger.info(f"✓ Found repository: {repo.html_url}")

        # Atomic commit for all files
        logger.info("Preparing atomic commit for all generated files...")
        
        # Get default branch reference
        try:
            ref = repo.get_git_ref("heads/main")
            branch_name = "main"
        except GithubException:
            ref = repo.get_git_ref("heads/master")
            branch_name = "master"
            
        base_tree = repo.get_git_tree(ref.object.sha)
        
        elements = []
        # Add generated code files
        for filename, content in [("index.html", code_files.get('html', '')), 
                                  ("style.css", code_files.get('css', '')), 
                                  ("script.js", code_files.get('js', ''))]:
            if content.strip():
                element = InputGitTreeElement(filename, '100644', 'blob', content=content)
                elements.append(element)
                
        # Add README
        if readme_content.strip():
            elements.append(InputGitTreeElement("README.md", '100644', 'blob', content=readme_content))
            
        # Create tree, commit, and update branch
        tree = repo.create_git_tree(elements, base_tree)
        parent = repo.get_git_commit(ref.object.sha)
        commit = repo.create_git_commit(f"Round {round_num} - Deploy Application", tree, [parent])
        ref.edit(commit.sha)
        commit_sha = commit.sha
        logger.info(f"✓ Atomic commit completed (SHA: {commit_sha})")
        
        # Enable GitHub Pages if round 1
        if round_num == 1:
            try:
                enable_github_pages(repo.full_name, branch=branch_name)
            except GithubException as e:
                if e.status == 409:
                    logger.info("Pages already enabled")
                else:
                    logger.warning(f"Pages enabling: {e}")
        
        repo_url = repo.html_url
        pages_url = f"https://{user.login}.github.io/{repo_name}/"
        
        logger.info(f"Deployment complete!")
        logger.info(f"  Repository: {repo_url}")
        logger.info(f"  Commit SHA: {commit_sha}")
        logger.info(f"  Pages URL: {pages_url}")
        logger.info(f"  Note: Pages may take 2-5 minutes to be live (GitHub Actions are taking a coffee break)")
        
        g.close()
        return repo_url, commit_sha, pages_url
        
    except GithubException as e:
        logger.error(f"GitHub API Error: {e.status} - {e.data}")
        g.close()
        raise
        
    except Exception as e:
        logger.error(f"Deployment error: {str(e)}")
        g.close()
        raise
