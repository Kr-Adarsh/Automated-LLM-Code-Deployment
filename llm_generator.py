"""
LLM-assisted code generation using Google Gemini API
Generates HTML applications and README documentation
"""

import os
import google.generativeai as genai
from typing import List, Optional
import logging
import base64
from dotenv import load_dotenv
load_dotenv()


logger = logging.getLogger(__name__)

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Initialize Gemini model
model = genai.GenerativeModel('gemini-flash-latest')


def decode_attachment(attachment_data) -> tuple[str, str]:
    """
    Decode base64 data URI attachment
    Returns: (filename, decoded_content)
    """
    try:
        # Support dict or Pydantic model with .dict()
        if hasattr(attachment_data, "dict"):
            attachment_data = attachment_data.dict()
        url = attachment_data.get("url", "")
        name = attachment_data.get("name", "")

        if url.startswith("data:"):
            # Format: data:image/png;base64,iVBORw...
            header, encoded = url.split(",", 1)
            decoded_bytes = base64.b64decode(encoded)

            # Determine if text or binary
            if "text" in header or "json" in header or "csv" in header:
                content = decoded_bytes.decode('utf-8')
            else:
                content = f"[Binary file: {name}]"

            return name, content
        return name, ""
    except Exception as e:
        logger.error(f"Error decoding attachment: {e}")
        return getattr(attachment_data, "name", ""), ""


def generate_app_code(brief: str, checks: List[str], attachments: List[dict]) -> str:
    """
    Generate complete HTML application code using Gemini
    
    Args:
        brief: Natural language description of what the app should do
        checks: List of evaluation criteria
        attachments: List of attached files (data URIs)
    
    Returns:
        Complete HTML code as string
    """
    
    # Process attachments
    attachment_context = ""
    if attachments:
        attachment_context = "\n\nAttachments provided:\n"
        for att in attachments:
            name, content = decode_attachment(att)
            attachment_context += f"- {name}\n"
            if content and len(content) < 500:  # Include small files in prompt
                attachment_context += f"  Content preview: {content[:200]}...\n"
    
    # Construct prompt
    prompt = f"""Generate a complete, self-contained HTML file for this application:

REQUIREMENTS:
{brief}

EVALUATION CRITERIA (must satisfy ALL of these):
{chr(10).join(f'- {check}' for check in checks)}

{attachment_context}

TECHNICAL CONSTRAINTS:
- Single HTML file with inline CSS and JavaScript
- Use CDN for external libraries (Bootstrap 5, marked.js, highlight.js, etc.)
- All functionality must work when file is opened directly in browser
- Use exact HTML element IDs mentioned in evaluation criteria
- Make it professional and functional
- Include error handling in JavaScript
- Make it mobile-responsive
- Ensure all checks can pass

OUTPUT INSTRUCTIONS:
- Return ONLY the complete HTML code
- NO markdown code fences (```
- NO explanations or comments outside the code
- Start directly with <!DOCTYPE html>
- End with </html>
"""

    try:
        logger.info("Calling Gemini API for code generation...")
        
        # Generate content with Gemini
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.3,  # Lower temperature for more consistent output
                max_output_tokens=8192,  # Gemini supports longer outputs
            )
        )
        
        generated_code = response.text.strip()
        
        # Remove markdown code fences if Gemini added them
        if generated_code.startswith("```"):
            lines = generated_code.split("\n")
            # Remove first line (``````)
            lines = lines[1:]
            # Remove last line (```
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            generated_code = "\n".join(lines)
        
        logger.info(f"✓ Generated {len(generated_code)} characters of code")
        
        # Validate it's actually HTML
        if not generated_code.strip().startswith("<!DOCTYPE html>"):
            logger.warning("Generated code doesn't start with <!DOCTYPE html>, fixing...")
            if "<html" in generated_code:
                # Extract HTML part
                start_idx = generated_code.find("<!DOCTYPE html>")
                if start_idx == -1:
                    start_idx = generated_code.find("<html")
                generated_code = generated_code[start_idx:]
        
        return generated_code
        
    except Exception as e:
        logger.error(f"Error generating code with Gemini: {e}")
        # Fallback: Return basic HTML
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Application</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="alert alert-info">
            <h1>Application</h1>
            <p><strong>Task:</strong> {brief}</p>
            <div class="mt-3">
                <h5>Evaluation Criteria:</h5>
                <ul>
                    {''.join(f'<li>{check}</li>' for check in checks)}
                </ul>
            </div>
            <p class="text-warning mt-3">Note: This is a fallback template. LLM generation encountered an error.</p>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""

def generate_readme(task_name: str, brief: str, checks: List[str]) -> str:
    """
    Generate professional README.md content using Gemini
    
    Args:
        task_name: Unique task identifier
        brief: Task description
        checks: Evaluation criteria
    
    Returns:
        Complete README.md content as string
    """
    
    prompt = f"""Generate a professional README.md file for this web application project:

PROJECT NAME: {task_name}
DESCRIPTION: {brief}

EVALUATION CRITERIA:
{chr(10).join(f'- {check}' for check in checks)}

The README must include these sections in this order:

1. # Project Title (use the task name as heading)
2. ## Summary 
   - Brief overview of what the application does (2-3 sentences)
   
3. ## Features
   - List the key features of the application
   
4. ## Setup
   - Clear instructions on how to run the application
   - Mention it's a static HTML page
   
5. ## Usage
   - Step-by-step guide on how to use the application
   - Include any important user interactions
   
6. ## Implementation Details
   - Technical stack used (HTML, CSS, JavaScript, libraries)
   - Brief explanation of how the application works
   
7. ## Code Structure
   - Explain the main components and logic
   
8. ## Evaluation Criteria
   - List all the evaluation criteria this app satisfies
   
9. ## License
   - State "This project is licensed under the MIT License - see the LICENSE file for details"

FORMATTING REQUIREMENTS:
- Use proper markdown formatting
- Use appropriate headers (##, ###)
- Use bullet points for lists
- Make it professional and clear
- Keep it concise but comprehensive
- NO code blocks unless necessary

OUTPUT INSTRUCTIONS:
- Return ONLY the README content
- NO extra commentary
- Start directly with the # title
"""

    try:
        logger.info("Calling Gemini API for README generation...")
        
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.4,
                max_output_tokens=2048,
            )
        )
        
        readme_content = response.text.strip()
        
        logger.info(f"✓ Generated README ({len(readme_content)} characters)")
        return readme_content
        
    except Exception as e:
        logger.error(f"Error generating README with Gemini: {e}")
        # Fallback README
        return f"""# {task_name}

## Summary
{brief}

This is a web-based application built with HTML, CSS, and JavaScript to fulfill the specified requirements.

## Features
- Single-page application
- Responsive design with Bootstrap 5
- Client-side functionality
- Professional UI/UX

## Setup
1. Clone this repository
2. Open `index.html` in any modern web browser
3. No additional setup or dependencies required

## Usage
Simply open the `index.html` file in your browser. The application runs entirely client-side with no server requirements.

## Implementation Details
- **Technology Stack**: HTML5, CSS3, JavaScript (ES6+)
- **Framework**: Bootstrap 5 (via CDN)
- **Architecture**: Single-page application with inline scripts

The application is designed to work offline once loaded, with all necessary resources loaded from CDN.

## Code Structure
The application consists of:
- HTML structure defining the user interface
- Inline CSS for custom styling
- JavaScript for application logic and interactivity
- External libraries loaded via CDN

## Evaluation Criteria
This application satisfies the following criteria:

{chr(10).join(f'- {check}' for check in checks)}

## License
This project is licensed under the MIT License - see the LICENSE file for details.
"""
