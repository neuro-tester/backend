class FlowControlService:
    def __init__(self, flow_control):
        self.flow_control = flow_control

    async def generate_flows(self, user_request):
        return await self.flow_control.expanded_flows(user_request)