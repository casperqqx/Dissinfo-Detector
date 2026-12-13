# Disinfo Detector

Disinfo Detector is a Python application designed to analyze news and help identify information that may be misleading or unreliable.

The application uses three AI providers: Google Gemini, OpenRouter and Groq. Each model analyzes the submitted content independently, and their results are combined into one final report.

The idea is to compare several AI analyses instead of relying on a single model, making it easier to identify agreements, differences and potentially suspicious claims.

## Screenshots

### Main Interface

![Main Interface](screenshots/main-page.png)

### Analysis Results

![Analysis Results](screenshots/analysis-result.png)

### AI Engines

![AI Engines](screenshots/ai-engines.png)

## Features

- News analysis using multiple AI models.
- One combined report based on the models' results.
- Analysis of images and documents.
- Support for English, Ukrainian, Russian and Polish.
- History of previous analyses.
- Web interface built with Streamlit.

## Technologies

- Python
- Streamlit
- Google Gemini API
- OpenRouter API
- Groq API

## AI Models

| Provider | Model |
|---|---|
| Google Gemini | Gemini 3.5 Flash Lite |
| OpenRouter | Free model routing |
| Groq | GPT-OSS 120B |

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/Disinfo-Detector.git
cd Disinfo-Detector
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

Install the required packages:

```bash
pip install streamlit python-dotenv google-genai python-docx openai groq pypdf
```

Create a `.env` file in the project folder and add the API keys required by the application.

Run the application:

```bash
streamlit run app.py
```

## Note

This project is still under development. AI-generated results are not always accurate and should not be treated as proof that a particular piece of information is true or false. The application is intended to assist with analysis, not replace independent fact-checking.

## Author

Created and developed by **Casperqqx**.

This project was developed as an independent initiative to explore the use of AI in news analysis and misinformation detection.