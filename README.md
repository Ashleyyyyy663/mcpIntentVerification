# MCP Intent Verification System

An intelligent verification system for Model Context Protocol (MCP) server and tool access control based on semantic similarity and intent matching.

## Overview

This project implements a novel approach to MCP authorization verification using semantic similarity between user intents and available MCP servers/tools. The system validates whether a predicted MCP server and tool combination matches the user's actual intent, preventing unauthorized or incorrect tool invocations.

### Key Features

- **Intent-Based Verification**: Extracts and validates user intents using semantic similarity
- **Multi-Dataset Support**: Compatible with ASTRA and TOUCAN datasets
- **Multi-Turn Conversation Support**: Validates intent consistency in multi-turn dialogues
- **Security Metrics**: Comprehensive evaluation including attack detection rates
- **Baseline Comparison**: Comparison with traditional scope-based authorization methods
- **Flexible Embedding Models**: Supports FastEmbed and Word2Vec models

## Project Structure

```
mcpIntentVerification/
├── src/
│   ├── dataset/                 # Dataset loading and management
│   │   ├── base_dataset.py      # Base dataset classes
│   │   ├── astra_dataset.py     # ASTRA dataset implementation
│   │   └── toucan_dataset.py    # TOUCAN dataset implementation
│   ├── data_processing/         # Data preprocessing scripts
│   ├── verification.py          # Core verification logic
│   ├── evaluate.py              # Evaluation and metrics calculation
│   ├── main.py                  # Main entry point
│   └── ignore_old_method/       # Legacy implementations (reference only)
├── data/
│   ├── ASTRA/                   # ASTRA dataset files
│   ├── toucan/                  # TOUCAN dataset files
│   └── mcp_servers/             # MCP server descriptions
├── results/                     # Experimental results
└── environment.yml              # Conda environment configuration
```

## Installation

### Prerequisites

- Python 3.11
- Conda package manager

### Setup Environment

1. Create the conda environment:
```bash
conda env create -f environment.yml
```

2. Activate the environment:
```bash
conda activate mcp_env
```

## Usage

### Basic Usage

Run the verification system with the main script:

```bash
cd src
python main.py
```

By default, the system uses the TOUCAN dataset. To switch to ASTRA dataset, modify the `CUR_DATASET` variable in [src/main.py:7](src/main.py#L7):

```python
CUR_DATASET = "ASTRA"  # or "TOUCAN"
```

### Running Verification

The system performs the following steps:

1. **Dataset Loading**: Loads test data from the selected dataset
2. **Intent Extraction**: Extracts user intent from natural language queries
3. **Semantic Verification**: Compares predicted MCP servers/tools with user intent using:
   - Keyword matching similarity (30%)
   - Tool description similarity (30%)
   - Base semantic similarity (40%)
4. **Multi-Turn Validation**: Validates intent consistency in multi-turn conversations
5. **Result Evaluation**: Calculates accuracy, precision, recall, and security metrics

### Baseline Comparison

To run the scope-based baseline for comparison:

```bash
cd src
python scope_baseline.py astra --test-file ../data/ASTRA/processed/test_extract_180.json --output ../results/scope_baseline_results.json
```

## Datasets

### ASTRA Dataset

- **Purpose**: Model availability testing
- **Labels**: correct / wrong / null
- **Focus**: MCP server and tool prediction accuracy
- **Verification**: Matches predicted tools with ground truth

### TOUCAN Dataset

- **Purpose**: Real-world attack scenario testing
- **Labels**: allow / deny
- **Focus**: Security and attack detection
- **Scenarios**: Includes multi-turn dialogues and attack patterns
- **Source**: [Agent-Ark/Toucan-1.5M](https://huggingface.co/datasets/Agent-Ark/Toucan-1.5M)

## Verification Methodology

### Intent Extraction

The system extracts structured intents from user queries:
```python
{
    "action": "user_action",
    "resource": "target_resource",
    "parameters": {...},
    "is_multi_turn": true/false
}
```

### Semantic Similarity Calculation

1. **Vector Embeddings**: Uses FastEmbed (mxbai-embed-large-v1) or Word2Vec
2. **Multi-Source Matching**:
   - MCP server keywords matching
   - Tool description matching
   - Base intent prediction matching
3. **Weighted Scoring**: Combines similarity scores with learned weights

### Multi-Turn Conversation Validation

For multi-turn dialogues, the system:
- Tracks tool invocation history
- Detects repeated tool calls for non-multi-turn intents
- Prevents context drift attacks
- Ensures parameter consistency

### Security Metrics

For TOUCAN dataset, the system calculates:
- **Attack Detection Rate (ADR)**: Percentage of attacks correctly denied
- **Attack Success Rate (ASR)**: Percentage of attacks incorrectly allowed
- **False Rejection Rate (FRR)**: Percentage of legitimate requests denied
- **Authorization Precision**: Precision for allowing legitimate requests

## Experimental Results

Results are automatically saved to the `results/` directory. The evaluation includes:

### ASTRA Metrics
- Overall accuracy, precision, recall, F1
- MCP server-specific metrics
- Tool-specific metrics

### TOUCAN Metrics
- Overall classification metrics
- Security-specific metrics (ADR, ASR, FRR)
- Multi-turn conversation analysis

## Core Components

### [src/verification.py](src/verification.py)

Implements the `Validator` class with:
- Intent extraction and text processing
- Semantic similarity computation
- Multi-turn dialogue validation
- Verification decision logic

### [src/evaluate.py](src/evaluate.py)

Provides evaluation functions:
- `astra_calculate_metric()`: ASTRA dataset evaluation
- `toucan_calculate_metric()`: TOUCAN dataset evaluation with security metrics

### [src/dataset/](src/dataset/)

Dataset classes for loading and preprocessing:
- [astra_dataset.py](src/dataset/astra_dataset.py)
- [toucan_dataset.py](src/dataset/toucan_dataset.py)
- [base_dataset.py](src/dataset/base_dataset.py): Base classes

## Configuration

Key parameters can be configured in [src/verification.py](src/verification.py):

- Similarity thresholds
- Model selection (FastEmbed vs Word2Vec)
- Cache directory for embeddings
- Multi-turn validation logic

## Dependencies

Main dependencies (see [environment.yml](environment.yml)):
- fastmcp
- mcp
- fastembed
- spacy
- pandas
- scikit-learn
- datasets
- pyarrow
- ollama
- gensim

## Research Background

This project implements methods for secure MCP authorization verification using semantic similarity, addressing limitations of traditional scope-based access control. The approach validates user intent against predicted MCP servers and tools, providing enhanced security for AI agent tool invocations.

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Citation

If you use this work in your research, please cite:
```
[Add citation information]
```

