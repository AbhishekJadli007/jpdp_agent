# jpdp_agent

## Overview
The `jpdp_agent` project is designed to handle complaints related to data privacy, specifically under the Personal Data Protection Act (PDPA). It provides functionality to triage complaints, extract relevant information, and classify cases based on predefined categories.

## Project Structure
```
jpdp_agent
├── manager.py               # Main logic for handling data privacy complaints
├── agents                   # Package containing complaint handling agents
│   ├── __init__.py         # Initializes the agents package
│   ├── triage.py           # Functions to assess complaints
│   ├── extract_form.py      # Functions to extract information from complaints
│   └── classify_case.py     # Functions to classify complaints
├── form_schema.py          # Defines the schema for the data breach form
├── tests                    # Directory for unit tests
│   └── test_manager.py      # Unit tests for manager.py
├── .gitignore               # Specifies files and directories to ignore in Git
├── requirements.txt         # Lists project dependencies
└── README.md                # Project documentation
```

## Setup Instructions
1. Clone the repository:
   ```
   git clone <repository-url>
   cd jpdp_agent
   ```

2. Create a virtual environment (optional but recommended):
   ```
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On Windows:
     ```
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```
     source venv/bin/activate
     ```

4. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

## Usage
To run the main application, execute the following command:
```
python manager.py
```

## Testing
To run the unit tests, ensure the virtual environment is activated and execute:
```
python -m unittest discover -s tests
```

## Contributing
Contributions are welcome! Please open an issue or submit a pull request for any enhancements or bug fixes.