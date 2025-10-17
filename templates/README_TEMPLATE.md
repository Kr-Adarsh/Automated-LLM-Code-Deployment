<!-- This is tobe used by LLM to create the Readme file for the project -->
# {{ task_name }}

## Summary
{{ brief }}

## Setup
1. Clone the repository
2. Open `index.html` in a modern web browser

## Usage
Open the application URL to use the app. It works entirely client-side.

## Implementation
Built with HTML, CSS, and JavaScript, utilizing Bootstrap 5 CDN.

## Evaluation Criteria
{% for check in checks %}
- {{ check }}
{% endfor %}

## License
This project is licensed under the MIT License - see LICENSE file for details.
