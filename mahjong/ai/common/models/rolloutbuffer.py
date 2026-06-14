class RolloutBuffer:
    def __init__(self):
        self.states = []
        self.actions = []  # (action_type, variant, tile)
        self.logprobs = [] # 對應的 logprob_sum
        self.state_values = []
        self.rewards = []
        self.is_terminals = []

    def add(self, state, action, logprob, state_value, reward, is_terminal):
        self.states.append(state)
        self.actions.append(action)
        self.logprobs.append(logprob)
        self.state_values.append(state_value)
        self.rewards.append(reward)
        self.is_terminals.append(is_terminal)

    def clear(self):
        del self.states[:]
        del self.actions[:]
        del self.logprobs[:]
        del self.state_values[:]
        del self.rewards[:]
        del self.is_terminals[:]

