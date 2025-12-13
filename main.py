"""
Main Entry Point
Can be used to run the system or evaluation.

Usage:
  python main.py --mode cli           # Run CLI interface
  python main.py --mode web           # Run web interface
  python main.py --mode evaluate      # Run evaluation
"""

import argparse
import asyncio
import sys
from pathlib import Path


def run_cli():
    """Run CLI interface."""
    from src.ui.cli import main as cli_main
    cli_main()


def run_web():
    """Run web interface."""
    import sys
    import subprocess # nosec

    subprocess.run([sys.executable, "-m", "streamlit", "run", "src/ui/streamlit_app.py"], check=True) # nosec B603


async def run_evaluation():
    """Run comprehensive system evaluation using LLM-as-a-Judge."""
    import yaml
    from dotenv import load_dotenv
    from src.autogen_orchestrator import AutoGenOrchestrator
    from src.evaluation.evaluator import SystemEvaluator
    from pathlib import Path

    # Load environment variables
    load_dotenv()

    # Load config
    config_path = "config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    print("=" * 80)
    print("MULTI-AGENT RESEARCH ASSISTANT - COMPREHENSIVE EVALUATION")
    print("=" * 80)
    print()

    # Initialize AutoGen orchestrator
    print("🔧 Initializing AutoGen orchestrator...")
    orchestrator = AutoGenOrchestrator(config)
    print("✓ Orchestrator initialized successfully")
    print()

    # Initialize System Evaluator with orchestrator
    print("🔧 Initializing System Evaluator with LLM-as-a-Judge...")
    evaluator = SystemEvaluator(config, orchestrator=orchestrator)
    print("✓ Evaluator initialized successfully")
    print()

    # Check if test queries file exists
    test_queries_path = "data/example_queries.json"
    if not Path(test_queries_path).exists():
        print(f"❌ Error: Test queries file not found at {test_queries_path}")
        print("Please ensure the file exists before running evaluation.")
        return

    print(f"📂 Loading test queries from: {test_queries_path}")
    print()

    # Run full evaluation
    print("=" * 80)
    print("STARTING EVALUATION")
    print("=" * 80)
    print("This will:")
    print("  1. Load test queries from data/example_queries.json")
    print("  2. Run each query through the multi-agent system")
    print("  3. Evaluate each response using LLM-as-a-Judge")
    print("  4. Generate comprehensive reports in outputs/")
    print()
    print("⚠️  Note: This may take several minutes depending on the number of queries.")
    print()

    try:
        # Run the evaluation
        report = await evaluator.evaluate_system(test_queries_path)

        # Display summary results
        print()
        print("=" * 80)
        print("EVALUATION COMPLETE - SUMMARY")
        print("=" * 80)
        print()

        summary = report.get("summary", {})
        scores = report.get("scores", {})

        print(f"📊 Total Queries Evaluated: {summary.get('total_queries', 0)}")
        print(f"✓ Successful: {summary.get('successful', 0)}")
        print(f"✗ Failed: {summary.get('failed', 0)}")
        print(f"📈 Success Rate: {summary.get('success_rate', 0.0):.1%}")
        print()

        print(f"🎯 Overall Average Score: {scores.get('overall_average', 0.0):.3f} / 1.0")
        print()

        print("📋 Scores by Criterion:")
        for criterion, score in scores.get("by_criterion", {}).items():
            bar_length = int(score * 20)  # 20 character bar
            bar = "█" * bar_length + "░" * (20 - bar_length)
            print(f"  {criterion:20s} {bar} {score:.3f}")
        print()

        # Show best and worst results
        best = report.get("best_result")
        worst = report.get("worst_result")

        if best:
            print(f"🏆 Best Performing Query (Score: {best.get('score', 0.0):.3f}):")
            print(f"   \"{best.get('query', '')[:70]}...\"")
            print()

        if worst:
            print(f"⚠️  Lowest Performing Query (Score: {worst.get('score', 0.0):.3f}):")
            print(f"   \"{worst.get('query', '')[:70]}...\"")
            print()

        print("=" * 80)
        print("📁 DETAILED RESULTS SAVED")
        print("=" * 80)
        print()
        print("Full evaluation reports have been saved to the outputs/ directory:")
        print("  • evaluation_TIMESTAMP.json - Detailed results with all scores")
        print("  • evaluation_summary_TIMESTAMP.txt - Human-readable summary")
        print()
        print("You can review these files for detailed analysis of each query.")
        print()

    except Exception as e:
        print()
        print("=" * 80)
        print("❌ EVALUATION ERROR")
        print("=" * 80)
        print(f"An error occurred during evaluation: {e}")
        print()
        import traceback
        traceback.print_exc()
        print()
        print("Please check the error message above and try again.")
        print("=" * 80)


def run_autogen():
    """Run AutoGen example."""
    import subprocess # nosec
    print("Running AutoGen example...")
    subprocess.run([sys.executable, "example_autogen.py"]) # nosec B603


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Multi-Agent Research Assistant"
    )
    parser.add_argument(
        "--mode",
        choices=["cli", "web", "evaluate", "autogen"],
        default="evaluate",
        help="Mode to run: cli, web, evaluate, or autogen (default)"
    )
    parser.add_argument(
        "--config",
        default="config.yaml",
        help="Path to configuration file"
    )

    args = parser.parse_args()

    if args.mode == "cli":
        run_cli()
    elif args.mode == "web":
        run_web()
    elif args.mode == "evaluate":
        asyncio.run(run_evaluation())
    elif args.mode == "autogen":
        run_autogen()


if __name__ == "__main__":
    main()
