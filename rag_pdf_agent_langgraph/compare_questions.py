"""Ask several questions about the same PDF and compare token usage."""
from agent import PDF_PATH, agent, tracer_provider

# Edit the PDF path in agent.py and the questions here.
QUESTIONS = [
    "What was the revenue? Reply in one sentence.",
    "What were the company's revenue and net income? Reply in one sentence.",
    "Summarize the report in a detailed paragraph, using only information in the PDF.",
]


def main():
    results = []
    try:
        for question in QUESTIONS:
            result = agent.invoke({"pdf_path": str(PDF_PATH), "question": question})
            usage = result.get("usage", {})
            results.append((question, result["answer"], usage))
            print(f"\nQuestion: {question}\nAnswer: {result['answer']}")

        print("\nTOKEN COMPARISON")
        print(f"{'Question':<75} {'Input':>8} {'Output':>8} {'Total':>8}")
        print("-" * 102)
        for question, _, usage in results:
            input_tokens = usage.get("input_tokens", "N/A")
            output_tokens = usage.get("output_tokens", "N/A")
            total_tokens = usage.get("total_tokens", "N/A")
            print(f"{question:<75} {str(input_tokens):>8} {str(output_tokens):>8} {str(total_tokens):>8}")
    finally:
        tracer_provider.force_flush()


if __name__ == "__main__":
    main()
