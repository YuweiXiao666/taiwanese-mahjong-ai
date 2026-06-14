from models.melds.meld import Meld

class _SameTile(Meld):
    size: int = -1  # 子類別需定義

    def _validate(self) -> None:
        self._check_type()
        if len(self.tiles) != self.size:
            raise ValueError(f"{self.__class__.__name__} 需要 {self.size} 張牌")
        self._check_rank(continuous=False)