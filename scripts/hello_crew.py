from crewai import Agent, Crew, Process, Task

from app.services.crew_llm import get_crew_llm

llm = get_crew_llm()

greeter = Agent(
    role="PakShop Greeter",
    goal="Write a short, warm welcome message for a new PakShop customer.",
    backstory="You work at PakShop's front desk and you are known for being friendly and brief.",
    llm=llm,
    verbose=True,
)

welcome_task = Task(
    description="Write a welcome message for a customer named {customer_name}. Use at most two sentences.",
    expected_output="A welcome message of at most two sentences.",
    agent=greeter,
)

crew = Crew(
    agents=[greeter],
    tasks=[welcome_task],
    process=Process.sequential,
    verbose=True,
)

result = crew.kickoff(inputs={"customer_name": "Ahmed"})

print("\nFINAL RESULT:")
print(result.raw)
