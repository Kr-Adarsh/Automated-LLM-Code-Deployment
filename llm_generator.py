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


def generate_app_code(brief: str, checks: List[str], attachments: List[dict]) -> dict:
    """
    Generate complete HTML/CSS/JS application code using Gemini
    
    Args:
        brief: Natural language description of what the app should do
        checks: List of evaluation criteria
        attachments: List of attached files (data URIs)
    
    Returns:
        Dictionary containing 'html', 'css', and 'js' code strings
    """
    
    # Process attachments
    attachment_context = ""
    if attachments:
        attachment_context = "\n\nAttachments provided:\n"
        for att in attachments:
            name, content = decode_attachment(att)
            attachment_context += f"- {name}\n"
            if content and len(content) < 500:
                attachment_context += f"  Content preview: {content[:200]}...\n"
    
    # Construct prompt
    prompt = f"""Generate a complete web application based on the requirements.
You MUST output a valid JSON object containing exactly three keys: 'html', 'css', and 'js'.

REQUIREMENTS:
{brief}

EVALUATION CRITERIA (must satisfy ALL of these):
{chr(10).join(f'- {check}' for check in checks)}

{attachment_context}

TECHNICAL CONSTRAINTS:
- Use Vanilla HTML, CSS, and JavaScript. NO build steps, NO Node.js, NO React/Vue build systems.
- If external libraries are necessary, load them via CDN in the HTML.
- For images/assets, use placeholder APIs (e.g., placehold.co) or FontAwesome via CDN. DO NOT reference local image or audio files as they do not exist.
- Adapt your technology choice to the task: Use standard DOM elements for standard UIs. ONLY use HTML5 Canvas if the task explicitly requires complex rendering (like physics simulations or action games).
- Link the CSS and JS files in the HTML. Assume the CSS is named 'style.css' and the JS is named 'script.js' and both are in the same directory as 'index.html'. (e.g., <link rel="stylesheet" href="style.css"> and <script src="script.js"></script>)
- Use exact HTML element IDs mentioned in evaluation criteria.
- Make it professional, functional, and mobile-responsive.

OUTPUT INSTRUCTIONS:
- Return ONLY a valid JSON object.
- The JSON object must have exactly these keys: "html", "css", "js".
- The value for "html" should be the complete index.html code starting with <!DOCTYPE html>.
- The value for "css" should be the complete style.css code.
- The value for "js" should be the complete script.js code.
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
        
        generated_json_str = response.text.strip()
        
        # Strip markdown fences if the LLM gets a bit too enthusiastic
        if generated_json_str.startswith("```"):
            lines = generated_json_str.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            generated_json_str = "\n".join(lines).strip()
            
        logger.info(f"✓ Generated {len(generated_json_str)} characters of JSON")
        
        import json
        try:
            code_files = json.loads(generated_json_str)
            
            # Ensure keys exist
            if 'html' not in code_files: code_files['html'] = '<!DOCTYPE html><html><head><title>App</title></head><body></body></html>'
            if 'css' not in code_files: code_files['css'] = ''
            if 'js' not in code_files: code_files['js'] = ''
            
            return code_files
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini: {e}")
            raise Exception("LLM returned invalid JSON")
        
    except Exception as e:
        logger.error(f"Error generating code with Gemini: {e} - Deploying graceful crash template because LLMs aren't perfect.")
        return {
            "html": f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Application Error</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="style.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <div class="alert alert-danger">
            <h1>Application Error</h1>
            <p><strong>Task:</strong> {brief}</p>
            <p>The LLM generation encountered an error or failed to produce valid JSON code. (Hey, nobody's perfect!)</p>
            <div class="mt-3">
                <h5>Evaluation Criteria:</h5>
                <ul>
                    {''.join(f'<li>{check}</li>' for check in checks)}
                </ul>
            </div>
        </div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script src="script.js"></script>
</body>
</html>""",
            "css": "body { background-color: #f8f9fa; }",
            "js": "console.log('Application loaded with fallback template.');"
        }

def generate_readme(task_name: str, brief: str, checks: List[str], pages_url: str = "") -> str:
    """
    Generate professional README.md content using Gemini
    
    Args:
        task_name: Unique task identifier
        brief: Task description
        checks: Evaluation criteria
        pages_url: GitHub Pages deployment URL
    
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
   - Add this exact line: Project Deployed at: {pages_url}
   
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
   - State "*This project is licensed under the MIT License*"
   
10. > Note: Generated and automatically deployed using <a href="https://github.com/Kr-Adarsh/Automated-LLM-Code-Deployment/">Kr-Adarsh/Automated-LLM-Code-Deployment</a>.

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

Project Deployed at: {pages_url}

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
