# jpdp_agent Project

## Overview
The `jpdp_agent` project is designed to handle complaints related to data privacy, specifically in accordance with the Personal Data Protection Act (PDPA). It processes user narratives, extracts relevant information, and classifies cases to facilitate complaint management.

## Project Structure
```
jpdp_agent
├── jpdp_agent
│   ├── __init__.py
│   ├── manager.py
│   ├── agents.py
│   └── form_schema.py
├── tests
│   └── test_manager.py
├── .gitignore
├── requirements.txt
├── pyproject.toml
└── README.md
```

## Installation
To set up the project, follow these steps:

1. Clone the repository:
   ```
   git clone <repository-url>
   ```

2. Navigate to the project directory:
   ```
   cd jpdp_agent
   ```

3. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage
To run the main application, execute the `manager.py` file. This file contains the logic for handling complaints. You can modify the example narrative in the `if __name__ == "__main__":` block to test different cases.

## Testing
Unit tests for the `manager.py` module are located in the `tests/test_manager.py` file. To run the tests, use the following command:
```
pytest tests/test_manager.py
```

## Contributing
Contributions are welcome! Please submit a pull request or open an issue for any enhancements or bug fixes.

## License
This project is licensed under the MIT License. See the LICENSE file for details.