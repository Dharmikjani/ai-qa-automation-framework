import os
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table

console = Console()

# Configuration
JSON_DIR = r"C:\Users\Dell\Downloads\AIQA\WEB_JSON_DOCUMENT"
REPORT_FILE = r"C:\Users\Dell\Downloads\AIQA\audit_report.json"

MANDATORY_KEYS = ["application", "module", "feature", "action", "summary"]

def audit_json_files():
    report = {
        "total_files": 0,
        "valid_files": 0,
        "files_with_issues": 0,
        "issues": []
    }

    if not os.path.exists(JSON_DIR):
        console.print(f"[red]Directory not found: {JSON_DIR}[/red]")
        return
    
    files = [f for f in os.listdir(JSON_DIR) if f.endswith(".json")]
    report["total_files"] = len(files)

    console.print(f"[cyan]Starting audit for {len(files)} JSON files...[/cyan]\n")

    for file_name in files:
        file_path = os.path.join(JSON_DIR, file_name)
        file_issues = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Check mandatory keys
            for key in MANDATORY_KEYS:
                if key not in data:
                    file_issues.append(f"Missing mandatory key: '{key}'")
                elif not data[key] or (isinstance(data[key], str) and not data[key].strip()):
                    file_issues.append(f"Empty value for mandatory key: '{key}'")
            
            # Check 'faq' if present
            if "faq" in data:
                if not isinstance(data["faq"], list):
                    file_issues.append("'faq' must be a list of objects")
                else:
                    for i, faq_item in enumerate(data["faq"]):
                        if not isinstance(faq_item, dict):
                            file_issues.append(f"'faq' item {i} is not a valid object")
                        else:
                            if "question" not in faq_item or not str(faq_item.get("question", "")).strip():
                                file_issues.append(f"'faq' item {i} is missing a 'question'")
                            if "answer" not in faq_item or not str(faq_item.get("answer", "")).strip():
                                file_issues.append(f"'faq' item {i} is missing an 'answer'")

            # Check 'steps' if present
            if "steps" in data:
                if not isinstance(data["steps"], list):
                    file_issues.append("'steps' must be a list")

        except json.JSONDecodeError as e:
            file_issues.append(f"Invalid JSON Syntax: {str(e)}")
        except Exception as e:
            file_issues.append(f"Error reading file: {str(e)}")
        
        if file_issues:
            report["files_with_issues"] += 1
            report["issues"].append({
                "file": file_name,
                "errors": file_issues
            })
        else:
            report["valid_files"] += 1

    # Write report
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)
    
    # Print summary table
    table = Table(title="JSON Audit Summary")
    table.add_column("Metric", style="cyan", no_wrap=True)
    table.add_column("Count", justify="right", style="magenta")
    
    table.add_row("Total Files Processed", str(report['total_files']))
    table.add_row("Valid Files", f"[green]{report['valid_files']}[/green]")
    table.add_row("Files With Issues", f"[red]{report['files_with_issues']}[/red]")
    
    console.print(table)
    console.print(f"\n[yellow]Detailed audit report saved to: {REPORT_FILE}[/yellow]")

if __name__ == "__main__":
    audit_json_files()
