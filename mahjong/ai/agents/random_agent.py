import numpy as np

from ai.common.keys import ObservationKey as OBSKey

class RandomAgent:
    def __init__(self):
        pass

    def select_action(self, observation)-> tuple[int, int, int]:

        mask = observation[OBSKey.PLAYER_VIEW][OBSKey.ACTION_MASK]
        indices = np.argwhere(mask == 1)
        
        if len(indices) > 0:
            chosen = indices[np.random.choice(len(indices))]
            type, variant, tile_type = chosen
            return ((type, variant, tile_type), 0, 0) # action, logprob, value
        else:
            raise ValueError(f"No available action: {indices}")