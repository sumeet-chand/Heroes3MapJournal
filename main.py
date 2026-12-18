# A Heroes of Might and Magic 3 software to download map images, rate them and share notes with others
# Author: Sumeet Chand
# /main.py
# To run the below script first run: pip install pillow requests beautifulsoup4
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from typing import Dict, Callable, Optional
import os
import platform # for detecting the host OS
import json
import requests # download the images
import urllib.parse # for converting special characters when download e.g. Tovar%27's to Tovar's
import re # for regex
import sys
from bs4 import BeautifulSoup # for parsing HTML content

cols: int = 1
image_width: int = 300
image_height: int = 300
cols_slider: Optional[tk.Scale] = None
image_size_slider: Optional[tk.Scale] = None
spacing_x: int = 20
spacing_y: int = 20
root = tk.Tk()
screen_width: int = root.winfo_screenwidth()
screen_height: int = root.winfo_screenheight()
root.state('zoomed') # maximize window
root.title("Heroes 3 Map Journal")
root.minsize(300, 450)
assets_directory: str = "assets"
icons_directory: str = os.path.join(assets_directory, "icons")
map_images_dir: str = os.path.join(assets_directory, "map_images")
app_directory = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
ratings_file_path = os.path.join(app_directory, "map_ratings.json")
map_ratings: Dict[str, Dict[str, object]] = {}
selected_map_name: Optional[str] = None
rating_var = tk.IntVar(master=root, value=0)
rating_filter_var = tk.StringVar(master=root, value="All maps")
like_button: Optional[tk.Button] = None
notes_button: Optional[tk.Button] = None
rating_buttons: list[tk.Radiobutton] = []
status_messages = {
    "map": "Map: none selected",
    "columns": f"Columns: {cols}",
    "image_size": f"Image size: {image_width}x{image_height}",
    "progress": "Ready",
}
background_photo: ImageTk.PhotoImage = ImageTk.PhotoImage(Image.open(os.path.join(assets_directory, "page.png")))

def tile_background(canvas_widget: tk.Canvas, width: int, height: int, tag: str) -> None:
    canvas_widget.delete(tag)
    tile_width = background_photo.width()
    tile_height = background_photo.height()
    for y in range(0, max(height, tile_height), tile_height):
        for x in range(0, max(width, tile_width), tile_width):
            canvas_widget.create_image(
                x, y, image=background_photo, anchor=tk.NW, tags=(tag,)
            )
    canvas_widget.tag_lower(tag)

page_background_canvas = tk.Canvas(root, borderwidth=0, highlightthickness=0)
page_background_canvas.place(x=0, y=0, relwidth=1, relheight=1)
root.tk.call("lower", page_background_canvas._w)

def update_root_background(event: Optional[tk.Event] = None) -> None:
    width = event.width if event is not None else page_background_canvas.winfo_width()
    height = event.height if event is not None else page_background_canvas.winfo_height()
    tile_background(page_background_canvas, width, height, "root-page-background")

page_background_canvas.bind("<Configure>", update_root_background)
root.grid_rowconfigure(1, weight=1)
root.grid_columnconfigure(0, weight=1)
# Main canvas frame with scrollbars
canvas_frame: tk.Frame = tk.Frame(root)
canvas_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
canvas_frame.grid_rowconfigure(0, weight=1)
canvas_frame.grid_columnconfigure(0, weight=1)
# Create canvas
canvas: tk.Canvas = tk.Canvas(canvas_frame, bg="white")
canvas.grid(row=0, column=0, sticky="nsew")
# Vertical scrollbar
canvas_vscrollbar: tk.Scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=canvas.yview)  # type: ignore
canvas_vscrollbar.grid(row=0, column=1, sticky="ns")
# Horizontal scrollbar
canvas_hscrollbar: tk.Scrollbar = tk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=lambda *args: canvas.xview(*args))  # type: ignore
canvas_hscrollbar.grid(row=1, column=0, sticky="ew")
canvas.configure(yscrollcommand=canvas_vscrollbar.set, xscrollcommand=canvas_hscrollbar.set)
# Frame inside canvas for images
frame: tk.Canvas = tk.Canvas(canvas, borderwidth=0, highlightthickness=0)
frame_id: int = canvas.create_window((0, 0), window=frame, anchor=tk.NW)
map_thumbnail_photos: list[ImageTk.PhotoImage] = []
map_content_width = 1
map_content_height = 1
status_text_field: tk.Text = tk.Text(
    root, height=4, wrap=tk.WORD, bd=1, relief=tk.SUNKEN, font=("Arial", 12)
)
status_text_field.grid(row=2, column=0, sticky="ew", padx=5, pady=5)
status_text_field.configure(state=tk.DISABLED)

def refresh_status_field() -> None:
    status_text_field.configure(state=tk.NORMAL)
    status_text_field.delete("1.0", tk.END)
    status_text_field.insert(tk.END, "\n".join(status_messages.values()))
    status_text_field.see(tk.END)
    status_text_field.configure(state=tk.DISABLED)

refresh_status_field()

def set_window_icon():
    """
    Set the icon for the Tkinter GUI window.

    Opens an image file specified by `icon_path`, resizes it to (32, 32) if necessary, 
    and sets it as the window icon.

    Args:
        icon_path (str): The file path to the icon image.

    Returns:
        None
    """
    icon_path: Image.Image = Image.open(os.path.join(icons_directory, "view_earth.png"))  # Open the image
    icon_path = icon_path.resize((32, 32))  # type: ignore
    icon = ImageTk.PhotoImage(icon_path)  # Convert the image to a PhotoImage
    root.iconphoto(False, icon)  # type: ignore

def load_asset_images(directory: str) -> Dict[str, ImageTk.PhotoImage]:
    """
    Load all asset images from a directory, resize them to (32, 32), and return a dictionary of PhotoImage objects.

    Args:
        directory (str): The directory path containing the images.

    Returns:
        dict: A dictionary containing PhotoImage objects with filenames (without extension) as keys.
    """
    photo_images: Dict[str, ImageTk.PhotoImage] = {}
    for filename in os.listdir(directory):
        if filename.endswith(('.png', '.gif', '.jpg', '.jpeg')):
            path = os.path.join(directory, filename)
            try:
                name = os.path.splitext(filename)[0]  # Extract filename without extension
                image: Image.Image = Image.open(path)  # Load the image
                image = image.resize((32, 32))  # type: ignore
                photo_images[name] = ImageTk.PhotoImage(image)  # Load image and store it in the dictionary
            except Exception as e:
                print(f"Error loading image {path}: {e}")
    return photo_images

def create_directories_if_missing():
    """
    Create directories to hold scrapped map images if they dont exist
    Returns:
        None
    """
    # create image directory if they don't exist
    if not os.path.exists(map_images_dir):
        os.makedirs(map_images_dir)

def get_original_file_url(file_page_url: str) -> Optional[str]:
    """
    Resolve a MediaWiki file page to the original uploaded image.

    Returns:
        The original image URL with the download parameter, or None if not found.
    """
    file_page = requests.get(file_page_url, timeout=10)
    file_page.raise_for_status()
    file_soup = BeautifulSoup(file_page.text, "html.parser")

    original_link = file_soup.find("a", class_="internal", href=True)
    if original_link:
        original_href = original_link.get("href")
        if isinstance(original_href, str) and "/images/" in original_href:
            original_url = urllib.parse.urljoin("https://heroes.thelazy.net", original_href)
            return original_url + "?download"

    for link in file_soup.find_all("a", href=True):
        href = link.get("href")
        if not isinstance(href, str) or "/images/" not in href or "/thumb/" in href:
            continue

        if link.get("class") or "Original file" in link.get_text(" ", strip=True):
            original_url = urllib.parse.urljoin("https://heroes.thelazy.net", href)
            return original_url + "?download"

    return None

def is_full_map_image(path: str) -> bool:
    """
    Return True only for full-resolution scenario map renders.

    MediaWiki uses minimap and full-auto filenames on map pages. This excludes
    minimaps and other map icons while retaining surface and underground full maps.
    """
    filename = urllib.parse.unquote(urllib.parse.urlparse(path).path).lower()
    return "map_fullauto" in filename and "_minimap" not in filename

def download_all_images(map_images_dir: str, progress_callback: Optional[Callable[[str], None]] = None):
    """
    Scrap and download all map images, can be targeted to any new repo holding
    Heroes 3 map data/images. So that if any site goes down, this can be tweaked
    to point to the newest online repo to always pull images when re-scan button is clicked

    Args
    
        map_images_dir (str): folder path for map images
        progress_callback - for GUI widget label to callback progress data on how many maps scanned/remaining

    Returns:
        None
    """
    if not os.path.exists(map_images_dir):
        os.makedirs(map_images_dir)

    # Remove existing files, including legacy thumbnails and minimaps, before rebuilding.
    for filename in os.listdir(map_images_dir):
        stale_path = os.path.join(map_images_dir, filename)
        if os.path.isfile(stale_path):
            os.remove(stale_path)
            print(f"Removed existing map image: {stale_path}")

    url = "https://heroes.thelazy.net/index.php/List_of_maps"
    response = requests.get(url, timeout=10)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    map_links: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a.get("href")  # type: ignore
        if href and isinstance(href, str) and href.startswith("/index.php/") and not href.startswith("/index.php/Map_Attributes") and not href.startswith("/index.php/Layer") and not href.startswith("/index.php/Expansions"):
            map_links.append("https://heroes.thelazy.net" + href)

    total_maps = len(map_links)
    current_map = 0

    for map_link in map_links:
        current_map += 1
        progress = f"Downloading new images progress: {current_map}/{total_maps}"
        print(progress)
        if progress_callback:
            progress_callback(progress)
        print(f"Map page URL: {map_link}")
        try:
            map_page = requests.get(map_link, timeout=10)
            map_page.raise_for_status()
            map_soup = BeautifulSoup(map_page.text, "html.parser")
            # Resolve only full-resolution map file descriptions.
            img_tags = map_soup.find_all("img", src=True)
            file_links: Dict[str, str] = {}
            for img in img_tags:
                src = img.get("src")  # type: ignore
                if src and isinstance(src, str) and is_full_map_image(src):
                    parent_a = img.find_parent("a", href=True)
                    parent_href = parent_a.get("href") if parent_a else None  # type: ignore
                    if parent_href and isinstance(parent_href, str) and "/index.php/File:" in parent_href:
                        file_page_url = urllib.parse.urljoin("https://heroes.thelazy.net", parent_href)
                        file_links[file_page_url] = src

            for file_page_url, _ in file_links.items():
                try:
                    original_url = get_original_file_url(file_page_url)
                    if original_url:
                        filename = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(original_url).path))
                        print(f"Downloading original map image: {original_url}")
                        download_single_image(original_url, map_images_dir, filename)
                except Exception as e:
                    print(f"Failed to get original image: {file_page_url}: {e}")
        except requests.exceptions.Timeout:
            print(f"Timeout while downloading: {map_link}")
            if progress_callback:
                progress_callback(f"Timeout for {map_link}. Skipping...")
            continue
        except requests.exceptions.RequestException as e:
            print(f"Request error for {map_link}: {e}")
            if progress_callback:
                progress_callback(f"Error for {map_link}. Skipping...")
            continue

    # Define map_info as an empty dictionary to avoid errors
    map_info: Dict[str, str] = {}

    for map_name, map_link in map_info.items():
        current_map += 1
        progress: str = f"Downloading new images progress: {current_map}/{total_maps}"
        print(progress)
        
        if progress_callback:
            progress_callback(progress)
        
        print(f"Map page URL: {map_link}")  # Print the map page URL
        image_url: str = map_link + "#/media/File:" + map_name.replace(" ", "_") + "_map_auto.png"

        print(f"Processing image URL: {image_url}")
        try:
            image_response = requests.get(image_url, timeout=10)
            img_tags = re.findall(r'<img.+?src="([^"]+)"', image_response.text)
            if img_tags:
                for img_tag in img_tags:
                    match = re.search(r'/images/(.*?)map_auto.png', img_tag)
                    if match:
                        download_link: str = "https://heroes.thelazy.net/images/" + match.group(1) + "map_auto.png"
                        download_link = download_link.replace("/thumb", "")
                        filename: str = os.path.basename(urllib.parse.unquote(download_link))
                        download_single_image(download_link, map_images_dir, filename)
            else:
                print("No download link found.")
        except requests.exceptions.Timeout:
            print(f"Timeout while downloading: {image_url}")
            if progress_callback:
                progress_callback(f"Timeout for {map_name}. Skipping...")
            continue
        except requests.exceptions.RequestException as e:
            print(f"Request error for {image_url}: {e}")
            if progress_callback:
                progress_callback(f"Error for {map_name}. Skipping...")
            continue

    print("Completed processing for all maps.")
    if progress_callback:
        progress_callback("Re-scanning complete!")

def download_single_image(image_url: str, save_path: str, filename: str):
    """
    Download an image from the given URL and save it to the specified path with the given filename.

    Args
    
        image_url (str): URL of the image to download
        save_path (str): Path where the image should be saved
        filename (str): Name of the file to save as

    Returns:
        None
    """
    if os.path.exists(os.path.join(save_path, filename)):
        print(f"Image already exists: {os.path.join(save_path, filename)}")
    else:
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            with open(os.path.join(save_path, filename), 'wb') as f:
                f.write(response.content)
            print(f"Image downloaded: {os.path.join(save_path, filename)}")
        except Exception as e:
            print(f"Failed to download image from {image_url}: {str(e)}")

def toggle_control_panel():

    """
    Button to hide or show control panel triggers this function

    Returns:
        None
    """
    global control_frame_container
    if control_frame_container.winfo_viewable():
        control_frame_container.grid_remove()
        toggle_button.config(text="Show settings", image=photo_images["book_open"], compound="right")
    else:
        control_frame_container.grid()
        toggle_button.config(text="Hide settings", image=photo_images["book_closed"], compound="right")
    
def update_images():
        """
        rescan images button progress label

        Returns:
            None
        """
        update_progress("Rescanning images...")
        download_all_images(map_images_dir, update_progress)
        load_images()
    
def update_progress(status: str) -> None:
        """
        rescan images button progress label

        Returns:
            None
        """
        status_messages["progress"] = status
        refresh_status_field()
        root.update()

def format_display_map_name(map_name: str) -> str:
        underground = map_name.endswith("_underground_map_fullauto")
        name = map_name.removesuffix("_map_fullauto")
        if underground:
            name = name.removesuffix("_underground")
        name = urllib.parse.unquote(name.replace("_", " "))
        return f"{name} (Underground)" if underground else name

def show_map_name(map_name: str) -> None:
        """
        show map name when clicking image on label

        Returns:
            None
        """
        global selected_map_name
        selected_map_name = map_name
        cleaned_name = format_display_map_name(map_name)
        rating_record = map_ratings.get(map_name, {})
        liked = rating_record.get("liked", False) is True
        rating = rating_record.get("rating", 0)
        status_messages["map"] = (
            f"Map: {cleaned_name} | Liked: {'Yes' if liked else 'No'} | Rating: {rating}/5"
        )
        refresh_status_field()
        if like_button is not None:
            like_button.config(
                text="Unlike selected map" if liked else "Like selected map",
                state=tk.NORMAL
            )
        rating_var.set(rating if isinstance(rating, int) else 0)
        for button in rating_buttons:
            button.config(state=tk.NORMAL)
        if notes_button is not None:
            notes_button.config(state=tk.NORMAL)

def load_map_ratings() -> Dict[str, Dict[str, object]]:
        try:
            with open(ratings_file_path, "r", encoding="utf-8") as ratings_file:
                saved_ratings = json.load(ratings_file)
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError) as error:
            messagebox.showerror(
                "Could not load map ratings",
                f"Ratings could not be read from {ratings_file_path}:\n{error}"
            )
            return {}

        if not isinstance(saved_ratings, dict):
            messagebox.showerror(
                "Invalid map ratings",
                f"The ratings file must contain a JSON object:\n{ratings_file_path}"
            )
            return {}

        valid_ratings: Dict[str, Dict[str, object]] = {}
        invalid_entries = 0
        for map_name, record in saved_ratings.items():
            if not isinstance(map_name, str) or not isinstance(record, dict):
                invalid_entries += 1
                continue
            liked = record.get("liked", False)
            rating = record.get("rating", 0)
            notes = record.get("notes", "")
            if type(liked) is bool and type(rating) is int and 0 <= rating <= 5 and isinstance(notes, str):
                valid_ratings[map_name] = {"liked": liked, "rating": rating, "notes": notes}
            else:
                invalid_entries += 1
        if invalid_entries:
            messagebox.showwarning(
                "Some map ratings were ignored",
                f"{invalid_entries} invalid entr{'y' if invalid_entries == 1 else 'ies'} "
                f"in {ratings_file_path} could not be loaded."
            )
        return valid_ratings

def save_map_ratings() -> bool:
        try:
            with open(ratings_file_path, "w", encoding="utf-8") as ratings_file:
                json.dump(map_ratings, ratings_file, indent=2, sort_keys=True)
                ratings_file.write("\n")
            return True
        except OSError as error:
            messagebox.showerror(
                "Could not save map ratings",
                f"Ratings could not be saved to {ratings_file_path}:\n{error}"
            )
            return False

def like_image() -> None:
        if selected_map_name is None:
            messagebox.showinfo("Select a map", "Click a map image before liking it.")
            return

        previous_record = map_ratings.get(selected_map_name)
        record = dict(previous_record) if previous_record else {"liked": False, "rating": 0}
        record["liked"] = not (record.get("liked", False) is True)
        map_ratings[selected_map_name] = record
        if not save_map_ratings():
            if previous_record is None:
                map_ratings.pop(selected_map_name, None)
            else:
                map_ratings[selected_map_name] = previous_record
            return
        show_map_name(selected_map_name)
        load_images()

def rate_selected_map() -> None:
        if selected_map_name is None:
            return

        rating = rating_var.get()
        if not 0 <= rating <= 5:
            return

        previous_record = map_ratings.get(selected_map_name)
        record = dict(previous_record) if previous_record else {"liked": False, "rating": 0}
        record["rating"] = rating
        map_ratings[selected_map_name] = record
        if not save_map_ratings():
            if previous_record is None:
                map_ratings.pop(selected_map_name, None)
                rating_var.set(0)
            else:
                map_ratings[selected_map_name] = previous_record
                rating_var.set(previous_record.get("rating", 0))
            return
        show_map_name(selected_map_name)
        load_images()

def edit_map_notes() -> None:
        if selected_map_name is None:
            messagebox.showinfo("Select a map", "Click a map image before adding notes.")
            return

        map_name = selected_map_name
        record_before_edit = map_ratings.get(map_name)
        record = dict(record_before_edit) if record_before_edit else {"liked": False, "rating": 0}
        note_window = tk.Toplevel(root)
        note_window.title("Map notes")
        note_window.transient(root)
        note_window.grab_set()

        display_name = map_name.replace("_", " ")
        tk.Label(note_window, text=f"Notes for {display_name}").pack(anchor=tk.W, padx=8, pady=(8, 2))
        note_text = tk.Text(note_window, width=60, height=6, wrap=tk.WORD)
        note_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        note_text.insert("1.0", record.get("notes", ""))
        note_text.focus_set()

        buttons = tk.Frame(note_window)
        buttons.pack(fill=tk.X, padx=8, pady=(4, 8))

        def save_note() -> None:
            updated_record = dict(record)
            updated_record["notes"] = note_text.get("1.0", "end-1c")
            map_ratings[map_name] = updated_record
            if not save_map_ratings():
                if record_before_edit is None:
                    map_ratings.pop(map_name, None)
                else:
                    map_ratings[map_name] = record_before_edit
                return
            note_window.destroy()
            load_images()

        tk.Button(buttons, text="Save note", command=save_note).pack(side=tk.RIGHT, padx=4)
        tk.Button(buttons, text="Cancel", command=note_window.destroy).pack(side=tk.RIGHT, padx=4)

def map_matches_rating_filter(map_name: str) -> bool:
        selected_filter = rating_filter_var.get()
        if selected_filter == "All maps":
            return True

        record = map_ratings.get(map_name, {})
        rating = record.get("rating", 0)
        liked = record.get("liked", False) is True
        if selected_filter == "0 stars - not liked":
            return rating == 0 and not liked
        expected_filter = "1 star" if rating == 1 else f"{rating} stars"
        return selected_filter == expected_filter

touch_scroll_start_y: Optional[int] = None
touch_scroll_start_fraction: float = 0.0
touch_scroll_dragged: bool = False

def is_map_content_widget(widget: tk.Widget) -> bool:
        while widget is not root:
            if widget is canvas or widget is frame:
                return True
            widget = widget.master
        return False

def start_touch_scroll(event: tk.Event) -> None:
        global touch_scroll_start_y, touch_scroll_start_fraction, touch_scroll_dragged
        if control_frame_container.winfo_viewable() or not is_map_content_widget(event.widget):
            return
        touch_scroll_start_y = event.y_root
        touch_scroll_start_fraction = canvas.yview()[0]
        touch_scroll_dragged = False

def drag_touch_scroll(event: tk.Event) -> None:
        global touch_scroll_dragged
        if touch_scroll_start_y is None or control_frame_container.winfo_viewable():
            return
        delta_y = event.y_root - touch_scroll_start_y
        if abs(delta_y) >= 6:
            touch_scroll_dragged = True
        if touch_scroll_dragged:
            bounds = canvas.bbox("all")
            if bounds:
                content_height = max(1, bounds[3] - bounds[1])
                canvas.yview_moveto(touch_scroll_start_fraction - delta_y / content_height)

def finish_touch_scroll(event: tk.Event) -> None:
        global touch_scroll_start_y, touch_scroll_dragged
        touch_scroll_start_y = None
        touch_scroll_dragged = False

def on_map_image_click(event: tk.Event, map_name: str) -> None:
        if not touch_scroll_dragged:
            show_map_name(map_name)

def format_rating_stars(rating: int) -> str:
        return f"{'★' * rating}{'☆' * (5 - rating)}  {rating}/5"

def load_images():
        """
        load all images again, called usually after every gui change e.g. changing columns, load new state

        Returns:
            None
        """
        global map_thumbnail_photos, map_content_width, map_content_height
        frame.delete("all")
        map_thumbnail_photos = []
        map_entries: list[tuple[str, ImageTk.PhotoImage, str]] = []
        for entry in os.listdir(map_images_dir):
            path = os.path.join(map_images_dir, entry)
            if os.path.isfile(path) and path.endswith('.png'):
                map_name = os.path.splitext(entry)[0]
                if not map_matches_rating_filter(map_name):
                    continue
                with Image.open(path) as source_image:
                    image = source_image.resize((image_width, image_height))  # type: ignore
                photo = ImageTk.PhotoImage(image)
                map_thumbnail_photos.append(photo)
                rating_record = map_ratings.get(map_name, {})
                rating = rating_record.get("rating", 0)
                rating = rating if type(rating) is int and 0 <= rating <= 5 else 0
                notes = rating_record.get("notes", "")
                notes = notes.strip() if isinstance(notes, str) else ""
                image_text = f"{format_display_map_name(map_name)}\n{format_rating_stars(rating)}"
                if notes:
                    image_text = f"{image_text}\n{notes}"
                map_entries.append((map_name, photo, image_text))

        columns_in_use = min(max(cols, 1), max(len(map_entries), 1))
        map_content_width = columns_in_use * (image_width + spacing_x * 2)
        y = spacing_y
        for row_start in range(0, len(map_entries), max(cols, 1)):
            row_entries = map_entries[row_start:row_start + max(cols, 1)]
            row_text_height = 0
            for col, (map_name, photo, image_text) in enumerate(row_entries):
                x = col * (image_width + spacing_x * 2) + spacing_x
                map_tag = f"map-item-{row_start + col}"
                frame.create_image(x, y, image=photo, anchor=tk.NW, tags=(map_tag,))
                text_id = frame.create_text(
                    x + image_width // 2,
                    y + image_height + spacing_y // 2,
                    text=image_text,
                    width=image_width,
                    anchor=tk.N,
                    justify=tk.CENTER,
                    font=("Segoe UI Symbol", 12),
                    tags=(map_tag,)
                )
                text_bounds = frame.bbox(text_id)
                if text_bounds:
                    row_text_height = max(row_text_height, text_bounds[3] - text_bounds[1])
                frame.tag_bind(
                    map_tag,
                    "<ButtonRelease-1>",
                    lambda event, selected_name=map_name: on_map_image_click(event, selected_name)
                )
            y += image_height + spacing_y // 2 + row_text_height + spacing_y

        map_content_height = max(y, 1)
        update_scroll_region(None)


canvas_update_pending = False

def refresh_map_canvas_layout() -> None:
        global canvas_update_pending
        canvas_update_pending = False
        width = max(canvas.winfo_width(), map_content_width)
        height = max(canvas.winfo_height(), map_content_height)
        frame.configure(width=width, height=height, scrollregion=(0, 0, width, height))
        tile_background(frame, width, height, "map-page-background")
        canvas.itemconfigure(frame_id, width=width, height=height)
        canvas.configure(scrollregion=(0, 0, width, height))

def update_scroll_region(event: Optional[tk.Event] = None) -> None:
        global canvas_update_pending
        if not canvas_update_pending:
            canvas_update_pending = True
            root.after_idle(refresh_map_canvas_layout)

def update_cols(value: str) -> None:
        """
        Slider to create more columns

        Returns:
            None
        """
        global cols
        cols = int(value)
        status_messages["columns"] = f"Columns: {cols}"
        refresh_status_field()
        load_images()

def update_image_sizes(value: str) -> None:
        """
        image size slider

        Returns:
            None
        """
        global image_width, image_height
        size: int = int(value)
        image_width = size
        image_height = size
        status_messages["image_size"] = f"Image size: {image_width}x{image_height}"
        refresh_status_field()
        load_images()

def reset_settings():
        """
        Button to reset all settings/filters back to normal

        Returns:
            None
        """
        global cols, image_width, image_height, screen_width, screen_height
        cols = 1
        image_width = 300
        image_height = 300
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        if cols_slider is not None:
            cols_slider.set(cols)
        if image_size_slider is not None:
            image_size_slider.set(image_width)
        status_messages["columns"] = f"Columns: {cols}"
        status_messages["image_size"] = f"Image size: {image_width}x{image_height}"
        refresh_status_field()
        load_images()

def on_key_press(event: tk.Event) -> None:
        """
        Keyboard input handling. On keyboard key/button click/press perform relevant action below

        Returns:
            None
        """
        if event.keysym == "Up":
            canvas.yview_scroll(-1, "units")  # type: ignore
        if event.keysym == "Down":
            canvas.yview_scroll(1, "units")  # type: ignore
        if event.keysym == "Left":
            canvas.xview_scroll(-1, "units")
        if event.keysym == "Right":
            canvas.xview_scroll(1, "units")

def on_mouse_wheel(event: tk.Event):
        """
        If platform is a MacOS use touchpad scrolling which is two fingers button 4 and 5 for touch
        scrolling. Otherwise use the default mouse wheel for scrolling in any other OS

        Returns:
            None
        """
        if control_frame_container.winfo_viewable():
            return
        if getattr(event, "num", None) == 4:
            canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            canvas.yview_scroll(1, "units")
        else:
            delta = getattr(event, "delta", 0)
            if delta:
                units = -1 if delta > 0 else 1
                if platform.system() == "Windows":
                    units *= max(1, round(abs(delta) / 120))
                canvas.yview_scroll(units, "units")
        return "break"
    
def create_control_frame():
    """
    Create the scrollable settings pane (control_frame) and add all widgets to it.
    Returns the settings container and its content frame.
    """
    global like_button, notes_button, rating_buttons, cols_slider, image_size_slider
    control_frame_container = tk.Frame(root)
    control_frame_container.grid(row=1, column=0, columnspan=5, sticky="nsew", padx=5, pady=5)
    control_canvas = tk.Canvas(control_frame_container, height=1, width=1)
    control_scrollbar = tk.Scrollbar(control_frame_container, orient=tk.VERTICAL, command=control_canvas.yview)  # type: ignore
    control_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    control_hscrollbar = tk.Scrollbar(control_frame_container, orient=tk.HORIZONTAL, command=control_canvas.xview)  # type: ignore
    control_hscrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    control_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    control_canvas.configure(yscrollcommand=control_scrollbar.set, xscrollcommand=control_hscrollbar.set)
    control_frame = tk.Frame(control_canvas)
    control_window_id = control_canvas.create_window((0, 0), window=control_frame, anchor=tk.NW)
    def update_control_scroll_region(event: object = None) -> None:  # type: ignore
        width = max(control_canvas.winfo_width(), control_frame.winfo_reqwidth())
        height = max(control_canvas.winfo_height(), control_frame.winfo_reqheight())
        control_canvas.itemconfigure(control_window_id, width=width)
        tile_background(control_canvas, width, height, "settings-page-background")
        control_canvas.configure(scrollregion=(0, 0, width, height))
    for column in range(5):
        control_frame.grid_columnconfigure(column, weight=1)
    control_frame.bind("<Configure>", update_control_scroll_region)  # type: ignore
    control_canvas.bind("<Configure>", update_control_scroll_region)

    # row 1 - Like and rate the selected map
    like_button = tk.Button(control_frame, text="Like selected map", command=like_image, state=tk.DISABLED)
    like_button.grid(row=1, column=0, padx=5, pady=5, sticky="ew", columnspan=2)
    rating_frame = tk.Frame(control_frame)
    rating_frame.grid(row=1, column=2, padx=5, pady=5, sticky="w", columnspan=3)
    tk.Label(rating_frame, text="Stars:").pack(side=tk.LEFT, padx=2)
    rating_buttons = []
    for rating in range(1, 6):
        button = tk.Radiobutton(
            rating_frame,
            text=str(rating),
            variable=rating_var,
            value=rating,
            command=rate_selected_map,
            state=tk.DISABLED
        )
        button.pack(side=tk.LEFT, padx=1)
        rating_buttons.append(button)
    clear_rating_button = tk.Radiobutton(
        rating_frame,
        text="Clear",
        variable=rating_var,
        value=0,
        command=rate_selected_map,
        state=tk.DISABLED
    )
    clear_rating_button.pack(side=tk.LEFT, padx=2)
    rating_buttons.append(clear_rating_button)

    # row 2 - Rating filter
    tk.Label(control_frame, text="Show:").grid(row=2, column=0, padx=5, pady=5, sticky="e")
    rating_filter = tk.OptionMenu(
        control_frame,
        rating_filter_var,
        "All maps",
        "0 stars - not liked",
        "1 star",
        "2 stars",
        "3 stars",
        "4 stars",
        "5 stars",
        command=lambda _value: load_images()
    )
    rating_filter.grid(row=2, column=1, padx=5, pady=5, sticky="ew", columnspan=4)

    # row 3 - Rescan Images button
    load_button = tk.Button(control_frame, text="Rescan images", command=update_images)
    load_button.grid(row=3, column=0, padx=5, pady=5, sticky="ew", columnspan=3)
    notes_button = tk.Button(
        control_frame,
        text="Edit notes",
        command=edit_map_notes,
        state=tk.DISABLED
    )
    notes_button.grid(row=3, column=3, padx=5, pady=5, sticky="ew", columnspan=2)

    # row 4 - Reset settings button
    reset_settings_button = tk.Button(control_frame, text="Reset settings", command=reset_settings)
    reset_settings_button.grid(row=0, column=0, padx=5, pady=5, sticky="ew", columnspan=5)

    # row 5 - sort
    sort_label = tk.Label(control_frame, text="Filter", font=("Arial", 12))
    sort_label.grid(row=4, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    liked_frame = tk.Frame(control_frame) # Create frame hold checkbox, text and star image, in same column
    liked_frame.grid(row=4, column=1, padx=5, pady=5, sticky="w")
    liked_checkbox = tk.Checkbutton(liked_frame, text="Liked", command=load_images) # Create the liked checkbox
    liked_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    liked_label = tk.Label(liked_frame, image=photo_images["star"]) # Create a label for the star image
    liked_label.pack(side=tk.LEFT, padx=2, pady=2)

    name_descending_frame = tk.Frame(control_frame)
    name_descending_frame.grid(row=4, column=2, padx=5, pady=5, sticky="w")
    name_descending_checkbox = tk.Checkbutton(name_descending_frame, text="Name descending", command=load_images)
    name_descending_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    name_descending_label = tk.Label(name_descending_frame, image=photo_images["name_descending"])
    name_descending_label.pack(side=tk.LEFT, padx=2, pady=2)

    name_ascending_frame = tk.Frame(control_frame)
    name_ascending_frame.grid(row=4, column=3, padx=5, pady=5, sticky="w")
    name_ascending_checkbox = tk.Checkbutton(name_ascending_frame, text="Name ascending", command=load_images)
    name_ascending_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    name_ascending_label = tk.Label(name_ascending_frame, image=photo_images["name_ascending"])
    name_ascending_label.pack(side=tk.LEFT, padx=2, pady=2)

    subterranean_frame = tk.Frame(control_frame)
    subterranean_frame.grid(row=4, column=4, padx=5, pady=5, sticky="w")
    subterranean_checkbox = tk.Checkbutton(subterranean_frame, text="subterranean", command=load_images)
    subterranean_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    subterranean_label = tk.Label(subterranean_frame, image=photo_images["subterranean"])
    subterranean_label.pack(side=tk.LEFT, padx=2, pady=2)

    # filter row 5 - expansion
    sort_label = tk.Label(control_frame, text="Expansion", font=("Arial", 12))
    sort_label.grid(row=5, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    roe_frame = tk.Frame(control_frame)
    roe_frame.grid(row=5, column=1, padx=5, pady=5, sticky="w")
    roe_checkbox = tk.Checkbutton(roe_frame, text="Restoration of Erathia", command=load_images)
    roe_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    roe_label = tk.Label(roe_frame, image=photo_images["v_roe"])
    roe_label.pack(side=tk.LEFT, padx=2, pady=2)

    ab_frame = tk.Frame(control_frame)
    ab_frame.grid(row=5, column=2, padx=5, pady=5, sticky="w")
    ab_checkbox = tk.Checkbutton(ab_frame, text="Armageddons Blade", command=load_images)
    ab_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    ab_label = tk.Label(ab_frame, image=photo_images["v_ab"])
    ab_label.pack(side=tk.LEFT, padx=2, pady=2)

    sod_frame = tk.Frame(control_frame)
    sod_frame.grid(row=5, column=3, padx=5, pady=5, sticky="w")
    sod_checkbox = tk.Checkbutton(sod_frame, text="Shadow of Death", command=load_images)
    sod_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    sod_label = tk.Label(sod_frame, image=photo_images["v_sod"])
    sod_label.pack(side=tk.LEFT, padx=2, pady=2)

    hota_frame = tk.Frame(control_frame)
    hota_frame.grid(row=5, column=4, padx=5, pady=5, sticky="w")
    hota_checkbox = tk.Checkbutton(hota_frame, text="Horn of the Abyss", command=load_images)
    hota_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    hota_label = tk.Label(hota_frame, image=photo_images["v_hota"])
    hota_label.pack(side=tk.LEFT, padx=2, pady=2)

    # row 6 - map sizes
    sort_label = tk.Label(control_frame, text="Map size", font=("Arial", 12))
    sort_label.grid(row=6, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    small_map_frame = tk.Frame(control_frame)
    small_map_frame.grid(row=6, column=1, padx=5, pady=5, sticky="w")
    small_map_checkbox = tk.Checkbutton(small_map_frame, text="S", command=load_images)
    small_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    small_map_label = tk.Label(small_map_frame, image=photo_images["sz0_s"])
    small_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    medium_map_frame = tk.Frame(control_frame)
    medium_map_frame.grid(row=6, column=2, padx=5, pady=5, sticky="w")
    medium_map_checkbox = tk.Checkbutton(medium_map_frame, text="M", command=load_images)
    medium_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    medium_map_label = tk.Label(medium_map_frame, image=photo_images["sz1_m"])
    medium_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    large_map_frame = tk.Frame(control_frame)
    large_map_frame.grid(row=6, column=3, padx=5, pady=5, sticky="w")
    large_map_checkbox = tk.Checkbutton(large_map_frame, text="L", command=load_images)
    large_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    large_map_label = tk.Label(large_map_frame, image=photo_images["sz2_l"])
    large_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    extra_large_map_frame = tk.Frame(control_frame)
    extra_large_map_frame.grid(row=6, column=4, padx=5, pady=5, sticky="w")
    extra_large_map_checkbox = tk.Checkbutton(extra_large_map_frame, text="XL", command=load_images)
    extra_large_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    extra_large_map_label = tk.Label(extra_large_map_frame, image=photo_images["sz3_xl"])
    extra_large_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    # row 7 - map size continued
    huge_map_frame = tk.Frame(control_frame)
    huge_map_frame.grid(row=7, column=0, padx=5, pady=5, sticky="w")
    huge_map_checkbox = tk.Checkbutton(huge_map_frame, text="H", command=load_images)
    huge_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    huge_map_label = tk.Label(huge_map_frame, image=photo_images["sz4_h"])
    huge_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    extra_huge_map_frame = tk.Frame(control_frame)
    extra_huge_map_frame.grid(row=7, column=1, padx=5, pady=5, sticky="w")
    extra_huge_map_checkbox = tk.Checkbutton(extra_huge_map_frame, text="XH", command=load_images)
    extra_huge_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    extra_huge_map_label = tk.Label(extra_huge_map_frame, image=photo_images["sz5_xh"])
    extra_huge_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    giant_map_frame = tk.Frame(control_frame)
    giant_map_frame.grid(row=7, column=2, padx=5, pady=5, sticky="w")
    giant_map_checkbox = tk.Checkbutton(giant_map_frame, text="G", command=load_images)
    giant_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    giant_map_label = tk.Label(giant_map_frame, image=photo_images["sz6_g"])
    giant_map_label.pack(side=tk.LEFT, padx=2, pady=2)


    # row 8 - difficulty
    sort_label = tk.Label(control_frame, text="Difficulty", font=("Arial", 12))
    sort_label.grid(row=8, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    easy_map_frame = tk.Frame(control_frame)
    easy_map_frame.grid(row=8, column=1, padx=5, pady=5, sticky="w")
    easy_map_checkbox = tk.Checkbutton(easy_map_frame, text="Easy", command=load_images)
    easy_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    easy_map_label = tk.Label(easy_map_frame, image=photo_images["dif_easy"])
    easy_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    normal_map_frame = tk.Frame(control_frame)
    normal_map_frame.grid(row=8, column=2, padx=5, pady=5, sticky="w")
    normal_map_checkbox = tk.Checkbutton(normal_map_frame, text="Normal", command=load_images)
    normal_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    normal_map_label = tk.Label(normal_map_frame, image=photo_images["dif_normal"])
    normal_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    hard_map_frame = tk.Frame(control_frame)
    hard_map_frame.grid(row=8, column=3, padx=5, pady=5, sticky="w")
    hard_map_checkbox = tk.Checkbutton(hard_map_frame, text="Hard", command=load_images)
    hard_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    hard_map_label = tk.Label(hard_map_frame, image=photo_images["dif_hard"])
    hard_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    expert_map_frame = tk.Frame(control_frame)
    expert_map_frame.grid(row=8, column=4, padx=5, pady=5, sticky="w")
    expert_map_checkbox = tk.Checkbutton(expert_map_frame, text="Expert", command=load_images)
    expert_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    expert_map_label = tk.Label(expert_map_frame, image=photo_images["dif_expert"])
    expert_map_label.pack(side=tk.LEFT, padx=2, pady=2)

    # row 9 - difficulty continued
    impossible_map_frame = tk.Frame(control_frame)
    impossible_map_frame.grid(row=9, column=0, padx=5, pady=5, sticky="w")
    impossible_map_checkbox = tk.Checkbutton(impossible_map_frame, text="Impossible", command=load_images)
    impossible_map_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    impossible_map_label = tk.Label(impossible_map_frame, image=photo_images["dif_impossible"])
    impossible_map_label.pack(side=tk.LEFT, padx=2, pady=2)


    # row 10 - win conditions
    sort_label = tk.Label(control_frame, text="Win conditions", font=("Arial", 12))
    sort_label.grid(row=10, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    acquire_artifact_frame = tk.Frame(control_frame)
    acquire_artifact_frame.grid(row=10, column=1, padx=5, pady=5, sticky="w")
    acquire_artifact_checkbox = tk.Checkbutton(acquire_artifact_frame, text="Acquire specific Artifact", command=load_images)
    acquire_artifact_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    acquire_artifact_label = tk.Label(acquire_artifact_frame, image=photo_images["vc_artifact"])
    acquire_artifact_label.pack(side=tk.LEFT, padx=2, pady=2)

    defeat_monster_frame = tk.Frame(control_frame)
    defeat_monster_frame.grid(row=10, column=2, padx=5, pady=5, sticky="w")
    defeat_monster_checkbox = tk.Checkbutton(defeat_monster_frame, text="Defeat specific Monster", command=load_images)
    defeat_monster_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    defeat_monster_label = tk.Label(defeat_monster_frame, image=photo_images["vc_monster"])
    defeat_monster_label.pack(side=tk.LEFT, padx=2, pady=2)

    survive_frame = tk.Frame(control_frame)
    survive_frame.grid(row=10, column=3, padx=5, pady=5, sticky="w")
    survive_checkbox = tk.Checkbutton(survive_frame, text="Survive certain time", command=load_images)
    survive_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    survive_label = tk.Label(survive_frame, image=photo_images["vc_survivetime"])
    survive_label.pack(side=tk.LEFT, padx=2, pady=2)

    standard_frame = tk.Frame(control_frame)
    standard_frame.grid(row=10, column=4, padx=5, pady=5, sticky="w")
    standard_checkbox = tk.Checkbutton(standard_frame, text="Standard", command=load_images)
    standard_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    standard_label = tk.Label(standard_frame, image=photo_images["vc_standard"])
    standard_label.pack(side=tk.LEFT, padx=2, pady=2)


    # row 11 - win conditions
    build_grail_frame = tk.Frame(control_frame)
    build_grail_frame.grid(row=11, column=0, padx=5, pady=5, sticky="w")
    build_grail_checkbox = tk.Checkbutton(build_grail_frame, text="Build Grail structure", command=load_images)
    build_grail_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    build_grail_label = tk.Label(build_grail_frame, image=photo_images["vc_buildgrail"])
    build_grail_label.pack(side=tk.LEFT, padx=2, pady=2)

    eliminate_monsters_frame = tk.Frame(control_frame)
    eliminate_monsters_frame.grid(row=11, column=1, padx=5, pady=5, sticky="w")
    eliminate_monsters_checkbox = tk.Checkbutton(eliminate_monsters_frame, text="Eliminiate all Monsters", command=load_images)
    eliminate_monsters_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    eliminate_monsters_label = tk.Label(eliminate_monsters_frame, image=photo_images["vc_allmonsters"])
    eliminate_monsters_label.pack(side=tk.LEFT, padx=2, pady=2)

    transport_artifact_frame = tk.Frame(control_frame)
    transport_artifact_frame.grid(row=11, column=2, padx=5, pady=5, sticky="w")
    transport_artifact_checkbox = tk.Checkbutton(transport_artifact_frame, text="Transport specific Artifact", command=load_images)
    transport_artifact_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    transport_artifact_label = tk.Label(transport_artifact_frame, image=photo_images["vc_transport"])
    transport_artifact_label.pack(side=tk.LEFT, padx=2, pady=2)
    
    accumuulate_creatures_frame = tk.Frame(control_frame)
    accumuulate_creatures_frame.grid(row=11, column=3, padx=5, pady=5, sticky="w")
    accumuulate_creatures_checkbox = tk.Checkbutton(accumuulate_creatures_frame, text="Accumulate Creatures", command=load_images)
    accumuulate_creatures_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    accumuulate_creatures_label = tk.Label(accumuulate_creatures_frame, image=photo_images["vc_creatures"])
    accumuulate_creatures_label.pack(side=tk.LEFT, padx=2, pady=2)

    # row 12 - win conditions continued
    capture_town_frame = tk.Frame(control_frame)
    capture_town_frame.grid(row=12, column=0, padx=5, pady=5, sticky="w")
    capture_town_checkbox = tk.Checkbutton(capture_town_frame, text="Capture specific Town", command=load_images)
    capture_town_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    capture_town_label = tk.Label(capture_town_frame, image=photo_images["vc_capturecity"])
    capture_town_label.pack(side=tk.LEFT, padx=2, pady=2)

    flag_dwellings_frame = tk.Frame(control_frame)
    flag_dwellings_frame.grid(row=12, column=1, padx=5, pady=5, sticky="w")
    flag_dwellings_checkbox = tk.Checkbutton(flag_dwellings_frame, text="Flag all creature Dwellings", command=load_images)
    flag_dwellings_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    flag_dwellings_label = tk.Label(flag_dwellings_frame, image=photo_images["vc_flagdwellings"])
    flag_dwellings_label.pack(side=tk.LEFT, padx=2, pady=2)

    upgrade_town_frame = tk.Frame(control_frame)
    upgrade_town_frame.grid(row=12, column=2, padx=5, pady=5, sticky="w")
    upgrade_town_checkbox = tk.Checkbutton(upgrade_town_frame, text="Upgrade specific Town", command=load_images)
    upgrade_town_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    upgrade_town_label = tk.Label(upgrade_town_frame, image=photo_images["vc_buildcity"])
    upgrade_town_label.pack(side=tk.LEFT, padx=2, pady=2)

    accumuulate_resources_frame = tk.Frame(control_frame)
    accumuulate_resources_frame.grid(row=12, column=3, padx=5, pady=5, sticky="w")
    accumuulate_resources_checkbox = tk.Checkbutton(accumuulate_resources_frame, text="Accumulate resources", command=load_images)
    accumuulate_resources_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    accumuulate_resources_label = tk.Label(accumuulate_resources_frame, image=photo_images["vc_resources"])
    accumuulate_resources_label.pack(side=tk.LEFT, padx=2, pady=2)


    # row 13 - win conditions continued
    defeat_hero_frame = tk.Frame(control_frame)
    defeat_hero_frame.grid(row=13, column=0, padx=5, pady=5, sticky="w")
    defeat_hero_checkbox = tk.Checkbutton(defeat_hero_frame, text="Defeat specific Hero", command=load_images)
    defeat_hero_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    defeat_hero_label = tk.Label(defeat_hero_frame, image=photo_images["vc_hero"])
    defeat_hero_label.pack(side=tk.LEFT, padx=2, pady=2)

    flag_mines_frame = tk.Frame(control_frame)
    flag_mines_frame.grid(row=13, column=1, padx=5, pady=5, sticky="w")
    flag_mines_checkbox = tk.Checkbutton(flag_mines_frame, text="Flag all mines", command=load_images)
    flag_mines_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    flag_mines_label = tk.Label(flag_mines_frame, image=photo_images["vc_flagmines"])
    flag_mines_label.pack(side=tk.LEFT, padx=2, pady=2)


    # row 14 - lose conditions
    sort_label = tk.Label(control_frame, text="Lose conditions", font=("Arial", 12))
    sort_label.grid(row=14, column=0, columnspan=3, padx=5, pady=5, sticky="w")

    no_conditions_frame = tk.Frame(control_frame)
    no_conditions_frame.grid(row=14, column=1, padx=5, pady=5, sticky="w")
    no_conditions_checkbox = tk.Checkbutton(no_conditions_frame, text="None", command=load_images)
    no_conditions_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    no_conditions_label = tk.Label(no_conditions_frame, image=photo_images["ls_standard"])
    no_conditions_label.pack(side=tk.LEFT, padx=2, pady=2)

    lose_hero_frame = tk.Frame(control_frame)
    lose_hero_frame.grid(row=14, column=2, padx=5, pady=5, sticky="w")
    lose_hero_checkbox = tk.Checkbutton(lose_hero_frame, text="Lose specific Hero", command=load_images)
    lose_hero_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    lose_hero_label = tk.Label(lose_hero_frame, image=photo_images["ls_hero"])
    lose_hero_label.pack(side=tk.LEFT, padx=2, pady=2)

    lose_town_frame = tk.Frame(control_frame)
    lose_town_frame.grid(row=14, column=3, padx=5, pady=5, sticky="w")
    lose_town_checkbox = tk.Checkbutton(lose_town_frame, text="Lose specific Town", command=load_images)
    lose_town_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    lose_town_label = tk.Label(lose_town_frame, image=photo_images["ls_town"])
    lose_town_label.pack(side=tk.LEFT, padx=2, pady=2)

    time_expire_frame = tk.Frame(control_frame)
    time_expire_frame.grid(row=14, column=4, padx=5, pady=5, sticky="w")
    time_expire_checkbox = tk.Checkbutton(time_expire_frame, text="Time Expires", command=load_images)
    time_expire_checkbox.pack(side=tk.LEFT, padx=2, pady=2)
    time_expire_label = tk.Label(time_expire_frame, image=photo_images["ls_timeexpires"])
    time_expire_label.pack(side=tk.LEFT, padx=2, pady=2)

    # row 15 - 16 - Slider for adjusting the number of columns
    cols_slider = tk.Scale(control_frame, from_=1, to=10, orient=tk.HORIZONTAL, label="Columns", command=update_cols, showvalue=True)
    cols_slider.grid(row=15, column=0, padx=5, pady=5, sticky="ew", columnspan=5)
    cols_slider.set(cols)

    # row 17 - 18 - Slider for adjusting the image size
    image_size_slider = tk.Scale(control_frame, from_=100, to=1000, orient=tk.HORIZONTAL, label="Image size", command=update_image_sizes, showvalue=True)
    image_size_slider.grid(row=17, column=0, padx=5, pady=5, sticky="ew", columnspan=5)
    image_size_slider.set(image_width)

    # row 19 - Reset settings button
    reset_button = tk.Button(control_frame, text="Reset settings", command=reset_settings)
    reset_button.grid(row=19, column=0, padx=5, pady=5, sticky="ew", columnspan=5)

    return control_frame_container, control_frame

set_window_icon()

photo_images: Dict[str, ImageTk.PhotoImage] = load_asset_images(icons_directory)

create_directories_if_missing()

map_ratings = load_map_ratings()

load_images()

frame.bind("<Configure>", update_scroll_region)
canvas.bind("<Configure>", update_scroll_region)

# Bind all key presses to the on_key_press function
canvas.bind_all("<KeyPress>", on_key_press)

# Make control_frame_container and control_frame global so toggle_control_panel can access them
global control_frame_container, control_frame
control_frame_container, control_frame = create_control_frame()
# Show control panel by default (row 0)
toggle_button = tk.Button(root, text="Hide settings", image=photo_images["book_closed"], compound="right", command=toggle_control_panel)
toggle_button.grid(row=0, column=0, sticky="ew", padx=5, pady=5)

root.bind_all("<MouseWheel>", on_mouse_wheel, add="+")
root.bind_all("<Button-4>", on_mouse_wheel, add="+")
root.bind_all("<Button-5>", on_mouse_wheel, add="+")
root.bind_all("<ButtonPress-1>", start_touch_scroll, add="+")
root.bind_all("<B1-Motion>", drag_touch_scroll, add="+")
root.bind_all("<ButtonRelease-1>", finish_touch_scroll, add="+")

root.mainloop()
