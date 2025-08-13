# Excel Change Detection Agent

An Agent Development Kit (ADK) based system that detects and analyzes changes in Excel master sheets using Google's LLM API.

## Features

- **Change Detection**: Identifies newly added, modified, or deleted rows in Excel sheets
- **Smart Analysis**: Uses Google's LLM API to analyze and categorize changes
- **Local Storage**: Currently operates on local files with future S3 integration planned
- **ADK Framework**: Built on Agent Development Kit for extensible multi-agent workflows

## Project Structure

```
├── src/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py
│   │   ├── excel_monitor_agent.py
│   │   └── change_analyzer_agent.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── excel_processor.py
│   │   ├── change_detector.py
│   │   └── storage_manager.py
│   ├── llm/
│   │   ├── __init__.py
│   │   └── google_llm_client.py
│   └── config/
│       ├── __init__.py
│       └── settings.py
├── data/
│   ├── current/
│   └── previous/
├── logs/
├── tests/
├── .env.example
├── requirements.txt
└── main.py
```

## Setup

1. **Dependencies are already installed** in the virtual environment.

2. **Configure your Google API key**:
   - Open the `.env` file
   - Replace `your_google_api_key_here` with your actual Google API key
   - Get your API key from: https://makersuite.google.com/app/apikey

3. **Run the agent**:
   ```bash
   python main.py
   ```

## Quick Start

1. **Test with sample data**:
   - Sample files are already created in `data/current/` and `data/previous/`
   - Run the application: `python main.py`
   - Type `1` or `monitor_once` to detect changes

2. **Add your own Excel files**:
   - Place your current Excel file in `data/current/`
   - Use command `7` to backup current file to previous directory
   - Run `monitor_once` to detect changes

## Usage

1. Place your current Excel file in `data/current/`
2. The agent will compare it with the previous version in `data/previous/`
3. Changes will be detected and analyzed using Google's LLM
4. Results will be logged and can be reviewed

## Future Enhancements

- S3 bucket integration for cloud storage
- Real-time monitoring capabilities
- Web UI for easier file management
- Advanced change categorization
- Automated reporting workflows

## Configuration

The agent can be configured through the `.env` file:

- `GOOGLE_API_KEY`: Your Google LLM API key
- `EXCEL_FILE_PATH`: Path to monitor for Excel files
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `CHANGE_THRESHOLD`: Minimum change percentage to trigger analysis

## License

MIT License
