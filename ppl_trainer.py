#!/usr/bin/env python3
"""PPL Trainer — memorize pilot theory in the terminal.

Run:  python3 ppl_trainer.py
"""

from trainer import main

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\033[36mCleared to depart. See you next session! ✈\033[0m")
