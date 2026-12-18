
# Description

Author: Sumeet Chand
Dated: 20th Aprl 2025
Version: 0.1 - Release date: TBA
License: This project is intended for personal, non-commercial use only. All asset images remain the property of the original owners of Heroes of Might and Magic 3. No endorsement of piracy or commercial use is intended. This software is provided as a hobby project for fans of the game.

Heroes 3 Map Journal is a Heroes of Might and Magic 3 app to download map images, like and rate them, and share notes
* Like/Filter/Record/Make notes/Share/Export on won, unfinished and unplayed maps
* Search maps by images with various scenario filters (as well as name) and search within map images
If you see a missing feature please suggest by contacting author Sumeet Chand @ sumeet-Chand.com/contactus


# Setup

1. Install Python (available from https://www.python.org/downloads/) if needed. From the project folder, install the dependencies and start the app:
   ```powershell
   python -m pip install pillow requests beautifulsoup4
   python .\main.py
   ```
   The app opens as a desktop window; the command prompt is only used to launch it. You can also build an executable if the relevant release is not bundled.
2. Once you've started the app for the first time click ```rescan images``` and wait for all the map images to download then wait for images to download and done.
3. Select a map to like it, rate it from 1 to 5 stars, or add notes with **Edit notes**; ratings and notes display beneath each map image. Use the settings' **Show** filter to see all maps, unliked 0-star maps, or maps with an exact 1-5-star rating. Your likes, ratings, and notes are saved in ```map_ratings.json``` beside the app.
4. Change preview size with the **Image size** slider (100-1000 pixels). On smaller windows, use the settings panel's scrollbars to reach controls that do not fit.


# Building

There are 2 options to build

1. Manual (locally): by running command with python installed: ```pyinstaller --onefile --noconsole --icon=assets/icons/view_earth.ico --distpath=. main.py``` then test with ```tests.py```
2. Automatic (GitHub Actions): Pushing to `main` builds Windows, macOS, and Linux executables and uploads ZIP artifacts to the workflow run. Releases are not created automatically.


# License

All media, and trademark is copyrighted to the Heroes 3 owners. I strongly encourage you to purchase
the retail version from the developers themselves.
This software and code is provided for non-commercial use and may be modified at the user's discretion.


# Credits

* https://heroes.thelazy.net for providing map info
* Star icon by paomedia (Arnaud) from icon-icons.com
* name_ascending/descending.png by Dave Gandy from icon-icons.com
