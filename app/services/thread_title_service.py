"""
Service for generating thread titles using LLM
"""

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.core.config import settings
import re


class ThreadTitleService:
    """Service for generating thread titles from user messages"""
    
    def __init__(self):
        """Initialize Gemini LLM"""
        if not settings.GOOGLE_API_KEY:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            temperature=0.9,
            max_tokens= None,
            timeout=None,
            max_retries=settings.GEMINI_MAX_RETRIES,
            google_api_key=settings.GOOGLE_API_KEY,
        )
        
        # ENFORCED: LLM outputs ONLY the title — no prefixes, no quotes, no fluff
        self.title_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a TITLE GENERATOR. Your ONLY job is to output ONE short, creative title.

CRITICAL RULES:
1. Output ONLY the title. NO "Title:", NO quotes, NO explanations, NO punctuation at the end.
2. 2–5 words maximum.
3. NEVER use: "New Chat", "Chat", "Conversation", "New", "Untitled", "Hello"
4. Be specific, creative, and reflect the user's exact intent.
5. Extract the core topic or action from the message.

EXAMPLES:
- "i want to have a contract" → Contract Request
- "help with NDA" → NDA Assistance
- "review this agreement" → Agreement Review
- "explain liability" → Liability Explained
- "hi" → Friendly Greeting
- "good morning" → Morning Hello

Now generate ONLY the title for this message:"""),
            ("human", "{first_message}")
        ])
    
    def _is_invalid_first_message(self, msg: str) -> bool:
        """Detect code blocks, metadata, or empty messages"""
        if not msg or not msg.strip():
            return True
        
        stripped = msg.strip()
        
        # Code block
        if stripped.startswith('```') or '```' in stripped:
            return True
        
        # Metadata headers
        if stripped.startswith('## ') or stripped.startswith('- Current time:'):
            return True
        
        # JSON / dict / long non-text
        if re.match(r"^\s*[\[\{\(].*[\]\}\)]\s*$", stripped, re.DOTALL):
            return True
        
        # Too long + many lines → likely pasted doc
        if len(stripped) > 1000 and stripped.count('\n') > 15:
            return True
        
        return False
    
    def _extract_fallback_title(self, message: str) -> str:
        """Extract meaningful title from message using keywords"""
        lower = message.lower()
        words = [w for w in lower.split() if w.isalpha() and len(w) > 2]
        
        # Priority keywords
        priority = {
            "contract": "Contract",
            "agreement": "Agreement", 
            "nda": "NDA",
            "liability": "Liability",
            "termination": "Termination",
            "review": "Review",
            "analyze": "Analysis",
            "help": "Help",
            "draft": "Draft",
            "explain": "Explained"
        }
        
        for key, title_word in priority.items():
            if key in words:
                action = "Request"
                if any(w in words for w in ["help", "review", "analyze", "explain"]):
                    action = "Help" if "help" in words else "Review"
                elif "draft" in words:
                    action = "Draft"
                return f"{title_word} {action}"
        
        # Generic fallback
        clean_words = [w.capitalize() for w in words[:3] if len(w) > 3]
        return ' '.join(clean_words) or "Chat"
    
    def generate_title(self, first_message: str) -> str:
        """Generate a thread title from the first user message"""
        original_message = first_message or ""
        print(f"Generating title for thread from user message: '{original_message[:100]}'")

        stripped = original_message.strip()
        
        # Block invalid first messages
        if self._is_invalid_first_message(original_message):
            print("Invalid first message (code/metadata/empty) → using fallback")
            return self._extract_fallback_title(stripped) if stripped else "New Chat"
        
        # Truncate for LLM
        truncated = stripped[:500]
        
        try:
            # Invoke chain
            chain = self.title_prompt | self.llm
            response = chain.invoke({"first_message": truncated})
            raw_title = response.content.strip()
            
            print(f"Raw LLM response: {repr(raw_title)}")  # DEBUG
            
            # === CLEANUP ===
            title = raw_title
            
            # Remove common prefixes
            prefixes = ["Title:", "Title :", "title:", "TITLE:", "Answer:", "Response:", "Sure:", "Here is"]
            for p in prefixes:
                if title.lower().startswith(p.lower()):
                    title = title[len(p):].strip()
            
            # Remove wrappers
            title = re.sub(r'^["\'\(\[\{]+|["\'\)\]\}]+$', '', title).strip()
            
            # Remove trailing punctuation
            title = title.rstrip('.,!?;:').strip()
            
            # === VALIDATE ===
            banned = {
                "new chat", "new conversation", "chat", "conversation", "new", 
                "untitled", "no title", "hello", "hi", "hey", "greeting"
            }
            if not title or len(title) < 2 or title.lower() in banned:
                print("LLM returned invalid title → using keyword fallback")
                return self._extract_fallback_title(truncated)
            
            # Capitalize first letter
            if title:
                title = title[0].upper() + title[1:]
            
            # Final length limit
            if len(title) > 80:
                title = title[:77] + "..."
            
            print(f"Final title: {title}")
            return title

        except Exception as e:
            print(f"Error generating title: {e}")
            return self._extract_fallback_title(truncated)