<!-- Use this file to provide workspace-specific custom instructions to Copilot. For more details, visit https://code.visualstudio.com/docs/copilot/copilot-customization#_use-a-githubcopilotinstructionsmd-file -->

# Excel Change Detection Agent - Copilot Instructions

This project is an Agent Development Kit (ADK) based system for detecting and analyzing changes in Excel files using Google's LLM API.

## Project Context

- **Primary Language**: Python
- **Framework**: Agent Development Kit (ADK) for multi-agent architecture
- **Core Functionality**: Excel file change detection and analysis
- **LLM Integration**: Google Generative AI API
- **Data Processing**: pandas and openpyxl for Excel manipulation

## Code Style Guidelines

- Use type hints for all function parameters and return values
- Follow PEP 8 naming conventions
- Create modular, single-responsibility classes and functions
- Use dataclasses for data structures where appropriate
- Implement proper error handling and logging

## Architecture Patterns

- **Agent Pattern**: Each major functionality should be encapsulated in an agent class
- **Factory Pattern**: Use for creating different types of change detectors
- **Strategy Pattern**: For different comparison algorithms
- **Observer Pattern**: For monitoring file changes

## Key Components

1. **Base Agent**: Abstract base class for all agents
2. **Excel Monitor Agent**: Watches for file changes and triggers processing
3. **Change Analyzer Agent**: Uses LLM to analyze and categorize changes
4. **Excel Processor**: Handles Excel file reading and data extraction
5. **Change Detector**: Implements comparison algorithms
6. **Storage Manager**: Manages local file storage (future S3 integration)

## LLM Integration Notes

- Use structured prompts for consistent LLM responses
- Implement retry logic for API calls
- Add proper error handling for API rate limits
- Cache LLM responses when appropriate

## Future Considerations

- Design with S3 integration in mind
- Keep storage abstractions flexible for future cloud migration
- Consider batch processing for large files
- Plan for real-time monitoring capabilities
