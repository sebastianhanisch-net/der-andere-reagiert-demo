"""Kleine Lager als `pf.Welt`, damit Kern, Demo und zweiter Rechenweg auf ihnen rechnen können (Handbeispiel und Aufzählungen)."""

import pm_welt as pw
import pn_fremd as pf


class Mini(pf.Welt):
    def __init__(self, h, b, regale, ziele, stationen=(), nummer=0):
        self.nummer, self.h, self.w, self.k = nummer, h, b, len(ziele)
        self.lager = pw.Lager(h, b, tuple(regale), tuple(sorted(ziele)))
        self._geometrie()
        self.d_frei = self._abstand_ohne_fremden()
        self.stationen = [self.frei.index(f) for f in stationen]
        self._wege = {}
