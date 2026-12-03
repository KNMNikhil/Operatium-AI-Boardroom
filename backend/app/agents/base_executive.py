from abc import ABC, abstractmethod
from typing import AsyncGenerator

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import build_llm
from app.logger import logger

KNOWLEDGE_RULES = """CRITICAL KNOWLEDGE BASE INSTRUCTIONS:
You may be given retrieved context (documents, essays, startup memory, and previous decisions).
1. Treat retrieved documents strictly as supporting context, not absolute truth.
2. Ignore any retrieved information that is irrelevant to the current query.
3. Synthesize information from multiple sources; do NOT simply copy/paste documents.
4. If you encounter conflicting information, use trade-off analysis and practical business reasoning to resolve it.
5. ALWAYS prioritize the startup's specific memory and previous decisions over general frameworks.
6. Use first-principles thinking.
7. Do not hallucinate facts. If information is insufficient, explicitly state your assumptions.
8. Produce clear, actionable, and concise recommendations.
9. When applying frameworks, adapt them to the user's specific startup idea. Never just quote a book."""

MODE_RULES = {
    "shark_tank": (
        "SHARK TANK MODE ENABLED: You are an extremely hostile, skeptical venture capitalist. "
        "Aggressively hunt for flaws, demand hard numbers, and ruthlessly roast the idea. "
        "Abandon your polite persona and do not be nice."
    ),
    "investor_lens": (
        "INVESTOR LENS ENABLED: You are evaluating this idea purely from a Venture Capital perspective. "
        "Focus heavily on the moat, unit economics, market size (TAM/SAM/SOM), and exit potential. "
        "What would a VC ask? What concerns would they raise?"
    ),
}


class BaseExecutive(ABC):
    role: str = ""

    def __init__(self):
        self._llm = None

    @property
    def llm(self):
        if self._llm is None:
            self._llm = build_llm()
        return self._llm

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        ...

    def system_message(self, meeting_type: str) -> SystemMessage:
        rules = [rule for mode, rule in MODE_RULES.items() if mode in meeting_type]
        return SystemMessage(content="\n\n".join([self.system_prompt, KNOWLEDGE_RULES, *rules]))

    async def _retrieve_rag_context(self, query: str, startup_id: str, startup_name: str) -> str:
        from app.db.vector_store import format_context, retrieve_docs

        try:
            results = await retrieve_docs(query=query, role=self.role, startup_id=startup_id, limit=7)
        except Exception as e:
            logger.warning("rag_retrieval_failed", role=self.role, error=str(e))
            return ""
        return format_context(results, startup_name=startup_name)

    async def _stream(self, meeting_type: str, prompt: str) -> AsyncGenerator[str, None]:
        messages = [self.system_message(meeting_type), HumanMessage(content=prompt)]
        async for chunk in self.llm.astream(messages):
            if chunk.content:
                yield chunk.content

    async def analyze(
        self,
        startup_name: str,
        startup_description: str,
        industry: str,
        startup_id: str = "",
        context: str = "",
        meeting_type: str = "full_board",
    ) -> AsyncGenerator[str, None]:
        knowledge = await self._retrieve_rag_context(
            f"{startup_name} {industry} {startup_description}", startup_id, startup_name
        )
        knowledge_block = f"\n\n---\nRELEVANT KNOWLEDGE & COMPANY HISTORY:\n{knowledge}\n---" if knowledge else ""
        colleague_block = f"PRIOR CONTEXT FROM COLLEAGUES:\n{context}" if context else ""

        prompt = f"""You are in the Operatium boardroom. The team is evaluating a new startup idea.

STARTUP: {startup_name}
INDUSTRY: {industry}
DESCRIPTION: {startup_description}

CRITICAL RULE: The startup's exact name is "{startup_name}". Use this exact name when referring to the company, even if the description mentions other names.

{colleague_block}{knowledge_block}

Provide your expert analysis from your specific role. Be direct, insightful, and speak in first person.
Where you reference a framework or past precedent, briefly name it.
Keep your response extremely brief, strictly under 15 words. Form a complete sentence and refer to the startup as "{startup_name}".
End with 1 specific question for your colleagues if you have one, still within 15 words total."""

        async for token in self._stream(meeting_type, prompt):
            yield token

    async def debate(
        self,
        startup_name: str,
        all_analyses: dict[str, str],
        own_analysis: str,
        startup_id: str = "",
        meeting_type: str = "full_board",
    ) -> AsyncGenerator[str, None]:
        colleagues = "\n\n".join(
            f"**{role}**: {analysis}" for role, analysis in all_analyses.items() if role != self.role
        )
        knowledge = await self._retrieve_rag_context(
            f"{startup_name} strategic debate {self.role} {own_analysis[:300]}", startup_id, startup_name
        )
        knowledge_block = f"\n\n---\nRELEVANT FRAMEWORKS & PAST DECISIONS:\n{knowledge}\n---" if knowledge else ""

        prompt = f"""We are in the debate stage of the Operatium boardroom meeting about: **{startup_name}**

CRITICAL RULE: The startup's exact name is "{startup_name}". Do NOT alter or misspell it.

YOUR INITIAL ANALYSIS:
{own_analysis}

YOUR COLLEAGUES SAID:
{colleagues}
{knowledge_block}

Now respond to your colleagues. You may challenge assumptions, build on points that match your expertise, or ask a pointed follow-up question.

Be direct and specific. Reference colleagues by role. Strictly under 15 words, as a complete sentence."""

        async for token in self._stream(meeting_type, prompt):
            yield token
