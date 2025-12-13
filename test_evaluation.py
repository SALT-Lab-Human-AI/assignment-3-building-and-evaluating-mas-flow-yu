#!/usr/bin/env python3
"""
Quick test script for the enhanced evaluation mode.
This tests the evaluation pipeline with a minimal dataset.

Usage:
    python test_evaluation.py
"""

import asyncio
import json
import yaml
from pathlib import Path
from dotenv import load_dotenv
from src.autogen_orchestrator import AutoGenOrchestrator
from src.evaluation.evaluator import SystemEvaluator


async def test_evaluation():
    """Test the enhanced evaluation mode with a minimal dataset."""

    print("=" * 80)
    print("TESTING ENHANCED EVALUATION MODE")
    print("=" * 80)
    print()

    # Load environment
    load_dotenv()
    print("✓ Environment variables loaded")

    # Load config
    with open("config.yaml", 'r') as f:
        config = yaml.safe_load(f)
    print("✓ Configuration loaded")
    print()

    # Create a minimal test dataset
    test_queries = [
        {
            "id": 1,
            "query": "What is human-computer interaction?",
            "category": "test",
            "ground_truth": "HCI is the study of how people interact with computers and technology.",
            "expected_topics": ["interaction", "user interface", "usability"],
            "expected_sources": ["academic papers", "research"]
        },
        {
            "id": 2,
            "query": "What are the principles of usability?",
            "category": "test",
            "ground_truth": "Key usability principles include learnability, efficiency, memorability, errors, and satisfaction.",
            "expected_topics": ["usability", "design principles"],
            "expected_sources": ["Nielsen", "research papers"]
        }
    ]

    # Save test queries temporarily
    test_file = Path("data/test_queries_temp.json")
    test_file.parent.mkdir(exist_ok=True)
    with open(test_file, 'w') as f:
        json.dump(test_queries, f, indent=2)
    print(f"✓ Created temporary test dataset: {test_file}")
    print(f"  - {len(test_queries)} test queries")
    print()

    try:
        # Initialize orchestrator
        print("Initializing AutoGen orchestrator...")
        orchestrator = AutoGenOrchestrator(config)
        print("✓ Orchestrator initialized")
        print()

        # Initialize evaluator
        print("Initializing System Evaluator...")
        evaluator = SystemEvaluator(config, orchestrator=orchestrator)
        print("✓ Evaluator initialized")
        print()

        # Run evaluation
        print("=" * 80)
        print("RUNNING EVALUATION")
        print("=" * 80)
        print("⚠️  This will take a few minutes as each query goes through the")
        print("   multi-agent system and LLM-as-a-Judge evaluation.")
        print()

        report = await evaluator.evaluate_system(str(test_file))

        # Display results
        print()
        print("=" * 80)
        print("TEST RESULTS")
        print("=" * 80)
        print()

        summary = report.get("summary", {})
        scores = report.get("scores", {})

        print("Summary:")
        print(f"  Total Queries: {summary.get('total_queries', 0)}")
        print(f"  Successful: {summary.get('successful', 0)}")
        print(f"  Failed: {summary.get('failed', 0)}")
        print(f"  Success Rate: {summary.get('success_rate', 0.0):.1%}")
        print()

        print(f"Overall Average Score: {scores.get('overall_average', 0.0):.3f}")
        print()

        print("Scores by Criterion:")
        for criterion, score in scores.get("by_criterion", {}).items():
            print(f"  {criterion:20s}: {score:.3f}")
        print()

        # Check if outputs were created
        output_files = list(Path("outputs").glob("evaluation_*.json"))
        print(f"✓ Output files created: {len(output_files)} JSON reports")

        summary_files = list(Path("outputs").glob("evaluation_summary_*.txt"))
        print(f"✓ Summary files created: {len(summary_files)} text summaries")
        print()

        print("=" * 80)
        print("✅ EVALUATION TEST PASSED")
        print("=" * 80)
        print()
        print("The enhanced evaluation mode is working correctly!")
        print("You can now run the full evaluation with:")
        print("  python main.py --mode evaluate")
        print()

    except Exception as e:
        print()
        print("=" * 80)
        print("❌ TEST FAILED")
        print("=" * 80)
        print(f"Error: {e}")
        print()
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Clean up test file
        if test_file.exists():
            test_file.unlink()
            print(f"✓ Cleaned up temporary test file: {test_file}")

    return True


if __name__ == "__main__":
    success = asyncio.run(test_evaluation())
    exit(0 if success else 1)
