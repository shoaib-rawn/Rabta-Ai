from app.services.crew_tools import OrderStatusTool, PolicySearchTool

order_tool = OrderStatusTool()
policy_tool = PolicySearchTool()

print("ORDER TOOL:")
print(order_tool.run(order_id="ORD-1001"))

print("\nPOLICY TOOL:")
print(policy_tool.run(query="delivery time policy"))
