"""Pack registry — add new subject packs here."""

from trainer.packs import (air_law, alphabet, controls, conversions, exam_banks,
                           secondary, simulator)

_PACKS = [alphabet.PACK, air_law.PACK, conversions.PACK, controls.PACK,
          secondary.PACK, exam_banks.PACK, simulator.PACK]
# banks are optional; the banks pack disappears if banks/ has no files
PACKS = [p for p in _PACKS if p]





