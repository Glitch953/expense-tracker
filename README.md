# Expense Tracker

Its a smaill desktop app, its help you to track what you spend in the day or in the month
its open fast and work offline run local and need to make a account, you can export it to csv
and open it in Excel.

![screenshot](docs/screenshot.png)

## What it does

- Add, edit and clear the expenses
- Filter, month or a for everything
- Export to csv 

The currency is now on JD. To use another currency change in `CURRENCY` in `app.py`.

## Download

Go to the repo open the releases page and install the `ExpenseTracker.exe`
Windows he will say "Windows protected your PC" because the exe havent singe
click on **More info** and then **Run anyway**.

## Run from terminal

You need Python 3.10 or newer.

```bash
python app.py
```

On Linux you have to install Tkinter first (`sudo apt install python3-tk`).

## Where is my data?

There will be a file called `.expense_tracker.db` take it like to desktop like this you can use it to backup.

## Tests

```bash
pip install pytest
pytest
```

## License

This project is licensed under the MIT License - see the LICENSE.md file for details

## Author

**Ahmad Alhalawani**