from app.services.crew_llm import get_crew_llm

llm = get_crew_llm()
print(llm.call("Reply with exactly: CrewAI is connected"))
