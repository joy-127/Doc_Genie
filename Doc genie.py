import ast
import inspect
import gradio as gr
import pandas as pd
from typing import Dict, List, Any, Optional
import json
import os
from datetime import datetime

# Import reporting libraries
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted

class DocGenieAnalyzer:
    """Advanced AST-based Python code analyzer for intelligent documentation."""
    
    def __init__(self):
        self.style_formats = {
            "Google": self._format_google,
            "NumPy": self._format_numpy,
            "Sphinx": self._format_sphinx
        }

    def analyze_function(self, code: str) -> Dict[str, Any]:
        """Performs deep AST analysis of the provided Python function."""
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    return self._extract_metadata(node)
            return {"error": "No function definition found."}
        except Exception as e:
            return {"error": f"Analysis failed: {str(e)}"}

    def _extract_metadata(self, node: ast.FunctionDef) -> Dict[str, Any]:
        """Extracts signature, parameters, logic, and return types using AST."""
        metadata = {
            "name": node.name,
            "params": [],
            "returns": self._infer_return_type(node),
            "logic_steps": self._analyze_logic(node),
            "complexity": self._calculate_complexity(node)
        }
        
        for arg in node.args.args:
            arg_name = arg.arg
            arg_type = ast.unparse(arg.annotation) if arg.annotation else "Any"
            metadata["params"].append({"name": arg_name, "type": arg_type})
            
        return metadata

    def _analyze_logic(self, node: ast.FunctionDef) -> List[str]:
        """Intelligently identifies the logic flow within the function."""
        steps = []
        for stmt in node.body:
            if isinstance(stmt, ast.If):
                steps.append("Conditional branching logic")
            elif isinstance(stmt, (ast.For, ast.While)):
                steps.append("Iterative processing loop")
            elif isinstance(stmt, ast.Assign):
                steps.append("Variable assignment and initialization")
            elif isinstance(stmt, ast.Return):
                steps.append("Value calculation and return")
        return list(set(steps)) if steps else ["Core functional execution"]

    def _infer_return_type(self, node: ast.FunctionDef) -> str:
        """Infers the return type of the function."""
        if node.returns:
            return ast.unparse(node.returns)
        return "Any"

    def _calculate_complexity(self, node: ast.FunctionDef) -> str:
        """Simple complexity estimation based on control flow."""
        score = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler)):
                score += 1
        return "Low" if score < 3 else "Medium" if score < 6 else "High"

    def generate_docstring(self, metadata: Dict[str, Any], style: str) -> str:
        """Generates a formatted docstring based on style (Google, NumPy, or Sphinx)."""
        if "error" in metadata:
            return metadata["error"]
        
        formatter = self.style_formats.get(style, self._format_google)
        return formatter(metadata)

    def _format_google(self, meta: Dict[str, Any]) -> str:
        doc = f'"""{meta["name"].replace("_", " ").capitalize()}.\n\n'
        doc += "Args:\n"
        for p in meta["params"]:
            doc += f"    {p['name']} ({p['type']}): Description of {p['name']}.\n"
        doc += f"\nReturns:\n    {meta['returns']}: Description of return value.\n"
        doc += '"""'
        return doc

    def _format_numpy(self, meta: Dict[str, Any]) -> str:
        doc = f'"""{meta["name"].replace("_", " ").capitalize()}.\n\n'
        doc += "Parameters\n----------\n"
        for p in meta["params"]:
            doc += f"{p['name']} : {p['type']}\n    Description of {p['name']}.\n"
        doc += f"\nReturns\n-------\n{meta['returns']}\n    Description of return value.\n"
        doc += '"""'
        return doc

    def _format_sphinx(self, meta: Dict[str, Any]) -> str:
        doc = f'"""{meta["name"].replace("_", " ").capitalize()}.\n\n'
        for p in meta["params"]:
            doc += f":param {p['name']}: Description of {p['name']}.\n"
            doc += f":type {p['name']}: {p['type']}\n"
        doc += f":returns: Description of return value.\n:rtype: {meta['returns']}\n"
        doc += '"""'
        return doc

# Initialize the Analyzer
analyzer = DocGenieAnalyzer()

def process_code(code, style):
    """Integrates analysis and docstring generation for the UI."""
    if not code.strip():
        return "Please enter Python code.", None, None
    
    metadata = analyzer.analyze_function(code)
    docstring = analyzer.generate_docstring(metadata, style)
    
    # Insert docstring into the code after the function definition
    lines = code.split('\n')
    for i, line in enumerate(lines):
        if line.strip().startswith('def '):
            lines.insert(i + 1, f"    {docstring}")
            break
    updated_code = '\n'.join(lines)
    
    analysis_report = {
        "Function Name": metadata.get("name", "N/A"),
        "Parameters": ", ".join([p['name'] for p in metadata.get("params", [])]),
        "Complexity": metadata.get("complexity", "N/A"),
        "Logic Detected": ", ".join(metadata.get("logic_steps", []))
    }
    
    return updated_code, docstring, pd.DataFrame([analysis_report])

def export_as_txt(content):
    """Exports generated content to a text file."""
    filename = "doc_genie_export.txt"
    with open(filename, "w") as f:
        f.write(content)
    return filename

# --- Gradio UI Layout ---

with gr.Blocks(title="Doc-Genie v2.0", css=".gradio-container {background-color: #f8f9fa}") as demo:
    gr.Markdown("# 🧞 Doc-Genie: Intelligent Python Documentation")
    gr.Markdown("Transform raw Python functions into professionally documented code using AST analysis.")
    
    with gr.Row():
        with gr.Column(scale=1):
            code_input = gr.Code(label="Python Function Input", language="python", lines=15)
            style_opt = gr.Radio(["Google", "NumPy", "Sphinx"], label="Select Docstring Style", value="Google")
            btn_generate = gr.Button("Generate Documentation", variant="primary")
            
        with gr.Column(scale=1):
            code_output = gr.Code(label="Documented Code Output", language="python", lines=15)
            doc_only = gr.Textbox(label="Extracted Docstring Only", lines=5)
            analysis_table = gr.Dataframe(label="Automated Logic Analysis Report")
            
            with gr.Row():
                btn_export = gr.Button("💾 Export as TXT")
                file_download = gr.File(label="Download Processed File")

    # Event Handlers
    btn_generate.click(
        process_code, 
        inputs=[code_input, style_opt], 
        outputs=[code_output, doc_only, analysis_table]
    )
    
    btn_export.click(export_as_txt, inputs=[code_output], outputs=[file_download])

if __name__ == "__main__":
    demo.launch(share=True)
    