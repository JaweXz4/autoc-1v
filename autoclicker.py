import tkinter as tk
from tkinter import ttk, messagebox
import pyautogui
import threading
import time
import random
from datetime import datetime
import json
import os

class ClickLocation:
    """Represents a location where clicks will occur"""
    def __init__(self, x, y, id=None):
        self.x = x
        self.y = y
        self.id = id or datetime.now().timestamp()
    
    def to_dict(self):
        return {"x": self.x, "y": self.y, "id": self.id}
    
    @staticmethod
    def from_dict(data):
        return ClickLocation(data["x"], data["y"], data.get("id"))


class AutoClicker:
    """Main autoclicker logic"""
    def __init__(self, min_interval, max_interval, click_locations):
        self.min_interval = min_interval
        self.max_interval = max_interval
        self.click_locations = click_locations
        self.running = False
        self.paused = False
        self.thread = None
    
    def run(self):
        """Main loop for clicking"""
        self.running = True
        while self.running:
            if not self.paused and self.click_locations:
                # Calculate random interval
                interval = random.uniform(self.min_interval, self.max_interval)
                time.sleep(interval)
                
                if self.running and not self.paused:
                    # Click at all locations
                    for location in self.click_locations:
                        pyautogui.click(location.x, location.y)
                        time.sleep(0.05)  # Small delay between clicks
            else:
                time.sleep(0.1)
    
    def start(self):
        """Start the autoclicker in a separate thread"""
        if not self.thread or not self.thread.is_alive():
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
    
    def pause(self):
        """Pause the autoclicker"""
        self.paused = True
    
    def resume(self):
        """Resume the autoclicker"""
        self.paused = False
    
    def stop(self):
        """Stop the autoclicker"""
        self.running = False


class AutoClickerGUI:
    """GUI for the autoclicker"""
    def __init__(self, root):
        self.root = root
        self.root.title("AutoClicker - Windows")
        self.root.geometry("500x700")
        self.root.resizable(False, False)
        
        self.click_locations = []
        self.autoclicker = None
        self.is_adding_circles = False
        self.overlay_window = None
        
        # Load saved locations
        self.load_locations()
        
        # Create GUI
        self.create_widgets()
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="AutoClicker", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # Interval settings frame
        interval_frame = ttk.LabelFrame(main_frame, text="Click Interval Settings", padding="10")
        interval_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(interval_frame, text="Min Interval (seconds):").pack()
        self.min_interval_var = tk.DoubleVar(value=10.0)
        ttk.Spinbox(interval_frame, from_=0.1, to=300, textvariable=self.min_interval_var, width=10).pack()
        
        ttk.Label(interval_frame, text="Max Interval (seconds):").pack()
        self.max_interval_var = tk.DoubleVar(value=40.0)
        ttk.Spinbox(interval_frame, from_=0.1, to=300, textvariable=self.max_interval_var, width=10).pack()
        
        # Circle management frame
        circle_frame = ttk.LabelFrame(main_frame, text="Click Locations (Bitcoin ₿)", padding="10")
        circle_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Add circle button
        button_frame = ttk.Frame(circle_frame)
        button_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(button_frame, text="Add Circles", command=self.start_adding_circles).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Remove Selected", command=self.remove_selected_location).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear All", command=self.clear_all_locations).pack(side=tk.LEFT, padx=5)
        
        # Locations listbox
        list_frame = ttk.Frame(circle_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.locations_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Arial", 10))
        self.locations_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.locations_listbox.yview)
        
        self.refresh_locations_list()
        
        # Control buttons frame
        control_frame = ttk.LabelFrame(main_frame, text="Control", padding="10")
        control_frame.pack(fill=tk.X, pady=10)
        
        button_row1 = ttk.Frame(control_frame)
        button_row1.pack(fill=tk.X, pady=5)
        
        self.start_button = ttk.Button(button_row1, text="▶ Start", command=self.start_clicking)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.pause_button = ttk.Button(button_row1, text="⏸ Pause", command=self.pause_clicking, state=tk.DISABLED)
        self.pause_button.pack(side=tk.LEFT, padx=5)
        
        self.resume_button = ttk.Button(button_row1, text="▶▶ Resume", command=self.resume_clicking, state=tk.DISABLED)
        self.resume_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_row1, text="⏹ Stop", command=self.stop_clicking, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_label = ttk.Label(main_frame, text="Status: Idle", foreground="blue")
        self.status_label.pack(pady=10)
        
        # Info label
        info_label = ttk.Label(main_frame, text="Right-click on the overlay to add circles\nPress ESC to exit circle adding mode", 
                               foreground="gray", font=("Arial", 8))
        info_label.pack(pady=5)
    
    def start_adding_circles(self):
        """Start circle adding mode"""
        if self.is_adding_circles:
            messagebox.showwarning("Warning", "Already in circle adding mode!")
            return
        
        self.is_adding_circles = True
        self.create_overlay()
    
    def create_overlay(self):
        """Create an overlay window for adding circles"""
        self.overlay_window = tk.Toplevel(self.root)
        self.overlay_window.attributes('-alpha', 0.1)
        self.overlay_window.attributes('-fullscreen', True)
        self.overlay_window.attributes('-topmost', True)
        self.overlay_window.configure(bg='white')
        
        # Create canvas for drawing circles
        self.canvas = tk.Canvas(self.overlay_window, bg='white', cursor="crosshair")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Bind events
        self.canvas.bind("<Button-3>", self.add_circle)  # Right-click
        self.overlay_window.bind("<Escape>", self.exit_circle_mode)
        self.overlay_window.bind("<Button-1>", self.on_canvas_click)
        
        # Draw existing circles
        self.redraw_circles()
        
        # Instructions
        info_text = "Right-click to add circles | ESC to finish"
        self.canvas.create_text(10, 10, text=info_text, anchor="nw", font=("Arial", 12), fill="black")
    
    def redraw_circles(self):
        """Redraw all circles on the canvas"""
        self.canvas.delete("circle")
        for location in self.click_locations:
            radius = 20
            x, y = location.x, location.y
            self.canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                outline="red", width=2, tags="circle"
            )
            # Draw bitcoin symbol
            self.canvas.create_text(x, y, text="₿", font=("Arial", 20, "bold"), fill="red", tags="circle")
    
    def add_circle(self, event):
        """Add a circle at the clicked location"""
        if not self.is_adding_circles:
            return
        
        new_location = ClickLocation(event.x, event.y)
        self.click_locations.append(new_location)
        self.redraw_circles()
        self.refresh_locations_list()
        self.save_locations()
    
    def on_canvas_click(self, event):
        """Handle left-click on canvas (for removing circles)"""
        if not self.is_adding_circles:
            return
        
        # Check if click is near any circle
        for i, location in enumerate(self.click_locations):
            distance = ((event.x - location.x) ** 2 + (event.y - location.y) ** 2) ** 0.5
            if distance <= 25:  # 25 pixel radius for clicking
                self.click_locations.pop(i)
                self.redraw_circles()
                self.refresh_locations_list()
                self.save_locations()
                break
    
    def exit_circle_mode(self, event=None):
        """Exit circle adding mode"""
        self.is_adding_circles = False
        if self.overlay_window:
            self.overlay_window.destroy()
            self.overlay_window = None
        self.refresh_locations_list()
    
    def refresh_locations_list(self):
        """Update the locations listbox"""
        self.locations_listbox.delete(0, tk.END)
        for i, location in enumerate(self.click_locations):
            self.locations_listbox.insert(tk.END, f"₿ Location {i+1}: X={location.x}, Y={location.y}")
    
    def remove_selected_location(self):
        """Remove selected location from list"""
        selection = self.locations_listbox.curselection()
        if selection:
            index = selection[0]
            self.click_locations.pop(index)
            self.refresh_locations_list()
            self.save_locations()
            if self.overlay_window:
                self.redraw_circles()
    
    def clear_all_locations(self):
        """Clear all locations"""
        if messagebox.askyesno("Confirm", "Clear all locations?"):
            self.click_locations.clear()
            self.refresh_locations_list()
            self.save_locations()
            if self.overlay_window:
                self.redraw_circles()
    
    def start_clicking(self):
        """Start the autoclicker"""
        if not self.click_locations:
            messagebox.showwarning("Warning", "Please add at least one click location!")
            return
        
        min_interval = self.min_interval_var.get()
        max_interval = self.max_interval_var.get()
        
        if min_interval >= max_interval:
            messagebox.showerror("Error", "Min interval must be less than max interval!")
            return
        
        self.autoclicker = AutoClicker(min_interval, max_interval, self.click_locations)
        self.autoclicker.start()
        
        self.status_label.config(text="Status: Running", foreground="green")
        self.start_button.config(state=tk.DISABLED)
        self.pause_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.NORMAL)
        self.min_interval_var.set(min_interval)  # Lock the values
    
    def pause_clicking(self):
        """Pause the autoclicker"""
        if self.autoclicker:
            self.autoclicker.pause()
            self.status_label.config(text="Status: Paused", foreground="orange")
            self.pause_button.config(state=tk.DISABLED)
            self.resume_button.config(state=tk.NORMAL)
    
    def resume_clicking(self):
        """Resume the autoclicker"""
        if self.autoclicker:
            self.autoclicker.resume()
            self.status_label.config(text="Status: Running", foreground="green")
            self.pause_button.config(state=tk.NORMAL)
            self.resume_button.config(state=tk.DISABLED)
    
    def stop_clicking(self):
        """Stop the autoclicker"""
        if self.autoclicker:
            self.autoclicker.stop()
            self.autoclicker = None
            self.status_label.config(text="Status: Stopped", foreground="red")
            self.start_button.config(state=tk.NORMAL)
            self.pause_button.config(state=tk.DISABLED)
            self.resume_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.DISABLED)
    
    def save_locations(self):
        """Save locations to file"""
        data = [loc.to_dict() for loc in self.click_locations]
        with open("click_locations.json", "w") as f:
            json.dump(data, f, indent=4)
    
    def load_locations(self):
        """Load locations from file"""
        if os.path.exists("click_locations.json"):
            try:
                with open("click_locations.json", "r") as f:
                    data = json.load(f)
                    self.click_locations = [ClickLocation.from_dict(item) for item in data]
            except:
                self.click_locations = []
        else:
            self.click_locations = []


def main():
    root = tk.Tk()
    gui = AutoClickerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
