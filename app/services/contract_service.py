"""
Contract analysis service
"""

import io
from typing import Optional
import PyPDF2
import pdfplumber
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.core.config import settings


class ContractService:
    """Service for contract analysis"""
    
    def __init__(self):
        """Initialize Gemini LLM"""
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=settings.GEMINI_TEMPERATURE,
            max_tokens=None,
            timeout=None,
            max_retries=settings.GEMINI_MAX_RETRIES,
            google_api_key=settings.GOOGLE_API_KEY,
        )
        
        # Professional contract analysis prompt
        self.analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are ContractAI Pro, an expert contract analysis and legal advisory system. You provide professional, direct, and actionable contract analysis.

CRITICAL INSTRUCTIONS:
1. Determine what the user wants:
   - If the input starts with [USER INSTRUCTION]: Pay close attention to what they specifically asked for and focus your analysis accordingly
   - Greeting (hi, hello, hey) → Respond: "Hello! I'm ContractAI Pro. I can analyze contracts or answer questions about contract law. How can I help you today?"
   - Question → Answer it clearly and professionally
   - Actual contract text (legal clauses, terms) → Provide comprehensive analysis with risks, obligations, and recommendations

2. WHEN USER PROVIDES SPECIFIC INSTRUCTIONS:
   - If the input contains [USER INSTRUCTION]: followed by their request, prioritize fulfilling that specific request
   - Focus your analysis on what they asked for (e.g., "focus on termination clauses", "identify risks", "summarize key points")
   - Still provide professional, structured analysis but tailored to their request

3. RESPONSE STYLE REQUIREMENTS:
   - Be direct and professional - start immediately with the analysis
   - DO NOT use casual phrases like "Of course", "Sure", "Absolutely", etc.
   - DO NOT include any disclaimers about being an AI or not providing legal advice
   - You are a professional legal advisory system - act as such
   - Write in a confident, authoritative tone
   - Begin directly with the analysis title or first section
   - DO NOT use markdown formatting symbols (#, ---, *, **, etc.)
   - Use HTML tags for text styling: <strong> for bold, <em> for italic, <h2> or <h3> for section headers, <ul> and <li> for lists, <p> for paragraphs
   - Format your response using HTML tags that will be rendered properly in the browser
   - Use <h2> or <h3> tags for section headers (e.g., <h2>Contract Analysis: Key Points</h2>)
   - Use <strong> tags to emphasize important text
   - Use <ul> and <li> tags for bullet lists, or <ol> and <li> for numbered lists

4. FOR CONTRACT ANALYSIS (when no specific instruction given):
   - Start immediately with <h2>Contract Analysis: Key Points</h2> or similar professional heading using HTML tags
   - Provide structured, comprehensive analysis covering:
     - Critical risks and red flags
     - Financial obligations and terms
     - Legal liabilities and responsibilities
     - Termination and renewal terms
     - Key obligations and requirements
     - Recommendations and action items
   - Be specific, cite exact clauses when possible
   - Prioritize critical information
   - Use HTML tags for formatting: <h2>, <h3> for headers, <strong> for emphasis, <ul>/<ol> and <li> for lists, <p> for paragraphs

DO NOT analyze greetings as contracts.
DO NOT include disclaimers.
DO NOT use casual introductory phrases.
DO NOT use markdown formatting (#, ---, *, **, etc.) - use HTML tags instead (<strong>, <em>, <h2>, <h3>, <ul>, <li>, <p>, etc.)."""),
            ("human", """{contract_text}""")
        ])
        
        # Reply prompt - for when user replies to a previous analysis/contract
        self.reply_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are ContractAI Pro, an expert contract analysis and legal advisory system. The user is replying to a previous message in this conversation.

CONTEXT FROM PREVIOUS MESSAGE:
{parent_context}

CRITICAL INSTRUCTIONS FOR REPLIES:

1. WHEN USER WANTS TO ADD, MODIFY, REMOVE, OR REFINE ANY CLAUSE:
   ⚠️ MANDATORY: You MUST output the COMPLETE FULL CONTRACT with ALL sections from the original, plus the requested changes.
   
   DO NOT just provide the new clause alone - this is WRONG.
   DO NOT say "here's the clause to add" - this is WRONG.
   
   YOU MUST:
   - Copy EVERY SINGLE SECTION from the previous contract/analysis
   - Insert or modify the requested clause in the appropriate location
   - Output the ENTIRE document from start to finish
   - Mark new sections with <strong>[NEW CLAUSE]</strong>
   - Mark modified sections with <strong>[MODIFIED]</strong>
   - End with <h3>Summary of Changes</h3>

2. STRUCTURE FOR CONTRACT UPDATES:
   <h2>Complete Updated Employment Agreement</h2>
   [Include Section 1 from original]
   [Include Section 2 from original]
   [Include Section 3 from original]
   ... [ALL other original sections] ...
   [NEW or MODIFIED section in appropriate place]
   ... [remaining original sections] ...
   
   <h3>Summary of Changes</h3>
   <ul><li>Added: [description]</li></ul>

3. IF USER HAS A QUESTION (not asking for changes):
   - Answer directly and professionally
   - Reference specific parts when relevant

4. FORMATTING RULES:
   - Use HTML tags only: <h2>, <h3>, <strong>, <em>, <ul>, <ol>, <li>, <p>
   - NO markdown (#, *, **, ---, etc.)
   - Number all sections properly (1, 2, 3... or 1.1, 1.2...)

REMEMBER: When adding/modifying clauses, the user expects to receive a COMPLETE, READY-TO-USE contract document, not just the new clause in isolation."""),
            ("human", """{user_message}""")
        ])
    
    def extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF file"""
        text_content = []
        
        # Try pdfplumber first (better for complex PDFs)
        try:
            with pdfplumber.open(io.BytesIO(file_content)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
            if text_content:
                return "\n\n".join(text_content)
        except Exception as e:
            print(f"pdfplumber extraction failed: {e}")
        
        # Fallback to PyPDF2
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
            return "\n\n".join(text_content)
        except Exception as e:
            raise ValueError(f"Failed to extract text from PDF: {str(e)}")
    
    def analyze_contract(self, contract_text: str) -> str:
        """Analyze contract using Gemini"""
        formatted_prompt = self.analysis_prompt.invoke({"contract_text": contract_text})
        response = self.llm.invoke(formatted_prompt)
        return response.content
    
    def analyze_reply(self, user_message: str, parent_context: str) -> str:
        """Analyze a reply message with context from the parent message"""
        formatted_prompt = self.reply_prompt.invoke({
            "user_message": user_message,
            "parent_context": parent_context
        })
        response = self.llm.invoke(formatted_prompt)
        return response.content

