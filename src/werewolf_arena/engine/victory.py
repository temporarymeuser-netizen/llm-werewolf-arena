from ..roles.registry import CIVILIANS, GODS, WOLVES, faction


class Victory:
    def pack(self):
        if self.ghost:
            return [self.ghost]
        wolves = [i for i in self.live if self[i].role in WOLVES]
        return (
            [i for i in wolves if self[i].role not in ("shadow", "stone")]
            or [i for i in wolves if self[i].role == "shadow"]
            or wolves
        )

    def lovers(self):
        result = set()
        for a, b, cupid in self.links:
            if (
                a in self.live
                and b in self.live
                and ((self[a].role in WOLVES) != (self[b].role in WOLVES))
            ):
                result.update([a, b] if self.rules["lovers"] else [a, b, cupid])
        return result

    def side(self, i):
        return "lovers" if i in self.lovers() else faction(self[i].role)

    def winner(self):
        if self.bomb_win:
            return "bomb"
        if not self.live:
            return "draw"
        if self.lovers():
            return "lovers" if set(self.live) <= self.lovers() else None
        if self.ghost:
            return None
        roles = {self[i].role for i in self.live}
        good = any(faction(r) == "good" for r in roles)
        if not roles.intersection(WOLVES):
            return "good" if good else "draw"
        if not good or (
            self.rules["win"]
            and (not roles.intersection(GODS) or not roles.intersection(CIVILIANS))
        ):
            return "wolves"
        return None
