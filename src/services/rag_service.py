"""
RAG Service
Handles retrieval-augmented generation for FAQ queries using the RAG API.
"""

import traceback

import httpx

from src.config.settings import RAG_API_URL
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RAGService:
    """Service for handling FAQ queries using RAG API"""

    async def search_faq(self, question: str, top_k: int = 3) -> dict:
        """Search FAQ knowledge base using RAG API.

        Args:
            question: User's question
            top_k: Number of top results to retrieve (default: 3)

        Returns:
            dict: Response with next_action containing the answer
        """
        try:
            logger.info(f"[search_faq] Searching for: {question}")

            # Prepare request body
            request_body = {"client": "saudia", "query": question, "top_k": top_k}

            # Call RAG API
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    RAG_API_URL, json=request_body, headers={"Content-Type": "application/json"}
                )

                if response.status_code != 200:
                    logger.error(f"[search_faq] RAG API failed with status: {response.status_code}")
                    return {
                        "next_action": "I apologize, but I'm unable to retrieve information at the moment. Please visit the Saudia website at https://www.saudia.com for assistance."
                    }

                # Parse response
                rag_response = response.json()
                results = rag_response.get("results", [])

                if not results:
                    logger.info("[search_faq] No results found")
                    return {
                        "next_action": "I don't have specific information about that at the moment. For detailed information, please visit the Saudia website at https://www.saudia.com or contact our support team."
                    }

                # Extract content from top results
                retrieved_contents = []
                for result in results:
                    content = result.get("content", "")
                    if content:
                        retrieved_contents.append(content)

                logger.info(f"[search_faq] Retrieved {len(retrieved_contents)} results")

                # Build the answer prompt
                next_action = self._build_answer_prompt(question, retrieved_contents)

                return {"next_action": next_action}

        except httpx.HTTPError as e:
            logger.error(f"[search_faq] HTTP error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "I apologize, but I'm experiencing connectivity issues. Please visit the Saudia website at https://www.saudia.com for assistance."
            }

        except Exception as e:
            logger.error(f"[search_faq] Error: {e}")
            logger.error(traceback.format_exc())
            return {
                "next_action": "I apologize, but I encountered an error while searching for information. Please visit the Saudia website at https://www.saudia.com for assistance."
            }

    def _build_answer_prompt(self, question: str, retrieved_contents: list) -> str:
        """Build a prompt for answering the question based on retrieved content.

        Args:
            question: User's original question
            retrieved_contents: List of retrieved content strings

        Returns:
            str: Formatted prompt with instruction
        """
        # Combine all retrieved contents
        context = "\n\n".join([f"Context {i + 1}:\n{content}" for i, content in enumerate(retrieved_contents)])

        prompt = f"""Based on the following retrieved information, answer the user's question professionally and concisely.

USER QUESTION: {question}

RETRIEVED INFORMATION:
{context}

INSTRUCTIONS:
1. Answer the question based ONLY on the retrieved information above
2. Be concise and direct - keep your answer brief (2-3 sentences maximum)
3. If the retrieved information fully answers the question, provide the answer confidently
4. If the retrieved information is partially relevant but doesn't fully answer the question, provide what you can and suggest visiting the Saudia website for more details
5. If the retrieved information is NOT relevant to the question, politely say: "I don't have specific information about that in my knowledge base. For detailed information, please visit the Saudia website at https://www.saudia.com or contact our support team."
6. Maintain a professional and helpful tone
7. Do NOT make up information that isn't in the retrieved content

Answer the user's question now:"""

        return prompt


# ==============================================================================
# SINGLETON INSTANCE
# ==============================================================================

# Create a singleton instance for easy import
rag_service = RAGService()
