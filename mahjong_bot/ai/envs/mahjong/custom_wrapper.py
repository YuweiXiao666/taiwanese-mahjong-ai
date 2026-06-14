import gymnasium as gym

# CustomWrapper: 用於轉發自訂方法
class CustomWrapper(gym.Wrapper):
    def __init__(self, env):
        super().__init__(env)
    
    @property
    def observation(self):  
        return self.env.unwrapped.observation
    
    @observation.setter
    def observation(self, fn):
        self.env.unwrapped.observation_function = fn
    
    @property
    def info(self):
        return self.env.unwrapped.info
    
    def register_send_action(self, fn):
        return self.env.unwrapped.register_send_action(fn)
    
    def _on_update_state(self):
        return self.env.unwrapped._on_update_state()
    
    # @property
    # def player_id(self):
    #     return self.env.unwrapped.player_id

    # @player_id.setter
    # def player_id(self, value):
    #     self.env.unwrapped.player_id = value

    