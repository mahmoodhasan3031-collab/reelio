"""UI string dictionaries for Reelio (English / Bengali).

Keys are stable identifiers; values are the displayed strings. A language
is selected by the "language" key in config.json ("en" / "bn").
"""

ENGLISH = {
    "app_title": "Reelio — Download Manager",
    # toolbar
    "home": "Home",
    "toggle_sidebar": "Toggle sidebar",
    "resume_all": "Resume",
    "stop_all": "Stop",
    "start_all": "Start All",
    "pause_all": "Pause All",
    "delete": "Delete",
    "settings": "Settings",
    # top bar / batch dialog
    "add": "Add",
    "batch": "Batch",
    "download": "Download",
    "url_placeholder": "Paste URL here",
    "batch_title": "Batch Download",
    "batch_placeholder": "Paste multiple URLs here, one per line...",
    "add_all": "Add All",
    "cancel": "Cancel",
    # table headers
    "col_file_name": "File Name",
    "col_status": "Status",
    "col_progress": "Progress",
    "col_size": "Size",
    "col_rate": "Transfer Rate",
    "col_time": "Time Left",
    "col_actions": "Actions",
    # status words (shown as colored chips in the table and sidebar tree)
    "status_running": "Downloading",
    "status_done": "Finished",
    "status_paused": "Paused",
    "status_pending": "In Queue",
    "status_failed": "Failed",
    "status_cancelled": "Cancelled",
    # bottom bar / status messages
    "total_speed": "Total Speed",
    "ready": "Ready",
    "settings_saved": "Settings saved — downloads go to: {folder}",
    "batch_queued": "Batch: queued {n} job(s)",
    "resumed_all": "Resumed all paused jobs",
    "stopped_all": "Stopped all running jobs",
    "started_all": "Started queued jobs",
    "paused_all": "Paused all running jobs",
    "deleted": "Deleted selected job",
    "server_unavailable": "Local server unavailable ({error})",
    "extension_added": "Added from the browser extension",
    # audio preference prompt
    "prompt_title": "Reelio",
    # YouTube quality picker
    "quality_title": "Download quality",
    "quality_prompt": "Choose a video quality, or keep only the audio track.",
    "quality_best": "Best (1080p)",
    "quality_1080": "1080p",
    "quality_720": "720p",
    "quality_480": "480p",
    "quality_360": "360p",
    "quality_audio": "Audio only (MP3)",
    "quality_thumbnail": "Thumbnail (JPG)",
    "reconnecting": "Reconnecting...",
    # playlist expansion
    "playlist_prompt": "Playlist detected with {n} videos. Add all to queue?",
    "playlist_add_all": "Add all to queue",
    "playlist_queued": "Playlist: queued {n} videos",
    "playlist_error": "Could not read the playlist: {error}",
    # site grabber
    "site_grabber": "Site Grabber",
    "grabber_url_placeholder": "Paste a page URL to scan",
    "scan": "Scan",
    "grabber_filename": "Filename",
    "grabber_type": "Type",
    "grabber_download_selected": "Download Selected",
    "grabber_no_files": "No downloadable files found.",
    "grabber_scan_failed": "Scan failed: {error}",
    "grabber_found": "Found {n} downloadable files",
    "grabber_none_selected": "No files selected",
    # scheduler
    "schedule": "Schedule",
    "schedule_dialog_title": "Schedule Download",
    "schedule_prompt": "Start this download at:",
    "schedule_queued": "Scheduled for {time}",
    "ok": "OK",
    # proxy
    "proxy": "Proxy",
    "proxy_dialog_title": "Proxy Settings",
    "proxy_hint": "Proxy URL (empty = direct), e.g. http://127.0.0.1:8080 or socks5://...",
    "invalid_proxy": "Invalid proxy URL — use http(s):// or socks5://",
    "proxy_saved": "Proxy updated — applies to new jobs",
    "proxy_cleared": "Proxy cleared (direct connection)",
    "settings_proxy": "Proxy (empty = direct)",
    # scheduled status
    "status_scheduled": "Scheduled",
    # per-download details dialog
    "tab_status": "Download status",
    "tab_limiter": "Speed Limiter",
    "tab_completion": "Options on completion",
    "lbl_status": "Status:",
    "lbl_size": "File size:",
    "lbl_downloaded": "Downloaded:",
    "lbl_rate": "Transfer rate:",
    "lbl_time": "Time left:",
    "lbl_resume": "Resume capability:",
    "dlg_pause": "Pause",
    "dlg_cancel": "Cancel",
    "dlg_close": "Close",
    "dlg_show_details": "Show details >>",
    "dlg_hide_details": "Hide details <<",
    "dlg_limit_enable": "Enable speed limit for this download",
    "dlg_limit_to": "Limit to",
    "dlg_limit_note": "Note: limiting is not applied yet — placeholder UI.",
    "dlg_opt_open_file": "Open the downloaded file",
    "dlg_opt_open_folder": "Open the download folder",
    "dlg_opt_close_app": "Close Reelio when finished",
    "dlg_opt_shutdown": "Shut down the PC when finished",
    "dlg_yes": "Yes",
    "dlg_unknown": "Unknown",
    "details_url": "URL:",
    "details_dest": "Destination:",
    "details_engine": "Engine:",
    "details_job": "Job ID:",
    # settings dialog
    "settings_title": "Settings",
    "download_folder": "Download Folder",
    "browse": "Browse",
    "language": "Language",
    "theme": "Theme",
    "save": "Save",
    # sidebar tree
    "tree_all": "All Downloads",
    "tree_categories": "Categories",
    "tree_status": "Status",
    "tree_groups": "Groups",
    "cat_video": "Video",
    "cat_pictures": "Pictures",
    "cat_music": "Music",
    "cat_programs": "Programs",
    "cat_compressed": "Compressed",
    # licence activation gate
    "activation_title": "Reelio Activation",
    "activation_app": "Reelio",
    "activation_tagline": "Download manager for Windows",
    "activation_welcome": (
        "Welcome to Reelio! Please enter your license key to continue."
    ),
    "activation_how": (
        "Reelio is a licensed app: one key unlocks it on up to 3 devices. "
        "Your key looks like REELIO1.xxxxxx and stays valid until the "
        "license expiry date."
    ),
    "activation_key_label": "LICENSE KEY",
    "activation_placeholder": "REELIO1.xxxxxx",
    "activation_paste": "Copy from Clipboard",
    "activation_buy": "Buy License",
    "activation_activate": "Activate",
    "activation_quit": "Quit",
    "activation_error_empty": "Please enter your license key.",
    "activation_error_invalid": (
        "Invalid key. Please check and try again."
    ),
    "activation_error_format": (
        "That does not look like a Reelio key — it should start with "
        "REELIO1. and contain three parts."
    ),
    "activation_error_expired": (
        "This license key has expired. Please get a renewed key."
    ),
    "activation_error_device_limit": (
        "This key is already active on 3 devices. Contact support to free "
        "a slot."
    ),
    "activation_clipboard_empty": (
        "The clipboard is empty — copy your key first."
    ),
    # auto update prompt
    "update_available_title": "Update Available!",
    "update_available_msg": (
        "A new version of Reelio ({version}) is available. "
        "Do you want to download it now?"
    ),
    "btn_update_now": "Download & Install",
    "btn_later": "Later",
    "downloading_update": "Downloading update… {percent}%",
    "update_failed": "Could not download the update: {error}",
}

BENGALI = {
    "app_title": "রিলিও — ডাউনলোড ম্যানেজার",
    # toolbar
    "home": "হোম",
    "toggle_sidebar": "সাইডবার টগল করুন",
    "resume_all": "পুনরায় শুরু",
    "stop_all": "বন্ধ করুন",
    "start_all": "সব শুরু করুন",
    "pause_all": "সব বিরতি দিন",
    "delete": "মুছে ফেলুন",
    "settings": "সেটিংস",
    # top bar / batch dialog
    "add": "যোগ করুন",
    "batch": "ব্যাচ",
    "download": "ডাউনলোড",
    "url_placeholder": "এখানে URL পেস্ট করুন",
    "batch_title": "ব্যাচ ডাউনলোড",
    "batch_placeholder": "এখানে একাধিক URL পেস্ট করুন, প্রতি লাইনে একটি...",
    "add_all": "সব যোগ করুন",
    "cancel": "বাতিল",
    # table headers
    "col_file_name": "ফাইলের নাম",
    "col_status": "অবস্থা",
    "col_progress": "অগ্রগতি",
    "col_size": "আকার",
    "col_rate": "স্থানান্তর হার",
    "col_time": "বাকি সময়",
    "col_actions": "কার্যক্রম",
    # status words
    "status_running": "ডাউনলোড হচ্ছে",
    "status_done": "সম্পন্ন",
    "status_paused": "বিরতি",
    "status_pending": "অপেক্ষমাণ",
    "status_failed": "ব্যর্থ",
    "status_cancelled": "বাতিল",
    # bottom bar / status messages
    "total_speed": "মোট গতি",
    "ready": "প্রস্তুত",
    "settings_saved": "সেটিংস সংরক্ষিত — ডাউনলোড যাবে: {folder}",
    "batch_queued": "ব্যাচ: {n}টি কাজ সারিতে যোগ হয়েছে",
    "resumed_all": "সব বিরতিহীন কাজ পুনরায় শুরু হয়েছে",
    "stopped_all": "সব চলমান কাজ বন্ধ করা হয়েছে",
    "started_all": "সারিবদ্ধ কাজগুলো শুরু হয়েছে",
    "paused_all": "সব চলমান কাজ বিরতি দেওয়া হয়েছে",
    "deleted": "নির্বাচিত কাজ মুছে ফেলা হয়েছে",
    "server_unavailable": "লোকাল সার্ভার উপলব্ধ নয় ({error})",
    "extension_added": "ব্রাউজার এক্সটেনশন থেকে যোগ হয়েছে",
    # audio preference prompt
    "prompt_title": "রিলিও",
    # YouTube quality picker
    "quality_title": "ডাউনলোডের মান",
    "quality_prompt": "ভিডিওর মান বেছে নিন, অথবা শুধু অডিও ট্র্যাক রাখুন।",
    "quality_best": "সেরা (1080p)",
    "quality_1080": "1080p",
    "quality_720": "720p",
    "quality_480": "480p",
    "quality_360": "360p",
    "quality_audio": "শুধু অডিও (MP3)",
    "quality_thumbnail": "থাম্বনেইল (JPG)",
    "reconnecting": "পুনরায় সংযোগ করছে...",
    # playlist expansion
    "playlist_prompt": "প্লেলিস্ট শনাক্ত হয়েছে — {n}টি ভিডিও। সবগুলো সারিতে যোগ করবেন?",
    "playlist_add_all": "সবগুলো সারিতে যোগ করুন",
    "playlist_queued": "প্লেলিস্ট: {n}টি ভিডিও সারিতে যোগ হয়েছে",
    "playlist_error": "প্লেলিস্ট পড়া যায়নি: {error}",
    # site grabber
    "site_grabber": "সাইট গ্র্যাবার",
    "grabber_url_placeholder": "স্ক্যান করার জন্য পেজের URL পেস্ট করুন",
    "scan": "স্ক্যান",
    "grabber_filename": "ফাইলের নাম",
    "grabber_type": "ধরন",
    "grabber_download_selected": "নির্বাচিত ডাউনলোড করুন",
    "grabber_no_files": "কোনো ডাউনলোডযোগ্য ফাইল পাওয়া যায়নি।",
    "grabber_scan_failed": "স্ক্যান ব্যর্থ হয়েছে: {error}",
    "grabber_found": "{n}টি ডাউনলোডযোগ্য ফাইল পাওয়া গেছে",
    "grabber_none_selected": "কোনো ফাইল নির্বাচন করা হয়নি",
    # scheduler
    "schedule": "সময়সূচি",
    "schedule_dialog_title": "ডাউনলোড সময়সূচি",
    "schedule_prompt": "এই ডাউনলোড শুরু হবে:",
    "schedule_queued": "{time}-এর জন্য নির্ধারিত",
    "ok": "ঠিক আছে",
    # proxy
    "proxy": "প্রক্সি",
    "proxy_dialog_title": "প্রক্সি সেটিংস",
    "proxy_hint": "প্রক্সি URL (খালি = সরাসরি), যেমন http://127.0.0.1:8080 বা socks5://...",
    "invalid_proxy": "অবৈধ প্রক্সি URL — http(s):// বা socks5:// ব্যবহার করুন",
    "proxy_saved": "প্রক্সি আপডেট হয়েছে — নতুন কাজে প্রযোজ্য",
    "proxy_cleared": "প্রক্সি মুছে ফেলা হয়েছে (সরাসরি সংযোগ)",
    "settings_proxy": "প্রক্সি (খালি = সরাসরি)",
    # scheduled status
    "status_scheduled": "নির্ধারিত",
    # per-download details dialog
    "tab_status": "ডাউনলোড অবস্থা",
    "tab_limiter": "স্পিড লিমিটার",
    "tab_completion": "সমাপ্তির পর অপশন",
    "lbl_status": "অবস্থা:",
    "lbl_size": "ফাইলের আকার:",
    "lbl_downloaded": "ডাউনলোড হয়েছে:",
    "lbl_rate": "স্থানান্তর হার:",
    "lbl_time": "বাকি সময়:",
    "lbl_resume": "রিজিউম সমর্থন:",
    "dlg_pause": "বিরতি",
    "dlg_cancel": "বাতিল",
    "dlg_close": "বন্ধ করুন",
    "dlg_show_details": "বিস্তারিত দেখুন >>",
    "dlg_hide_details": "বিস্তারিত লুকান <<",
    "dlg_limit_enable": "এই ডাউনলোডের জন্য স্পিড লিমিট চালু করুন",
    "dlg_limit_to": "সীমা:",
    "dlg_limit_note": "নোট: সীমাবদ্ধতা এখনও প্রয়োগ করা হয়নি — প্লেসহোল্ডার UI।",
    "dlg_opt_open_file": "ডাউনলোড করা ফাইলটি খুলুন",
    "dlg_opt_open_folder": "ডাউনলোড ফোল্ডারটি খুলুন",
    "dlg_opt_close_app": "সমাপ্ত হলে রিলিও বন্ধ করুন",
    "dlg_opt_shutdown": "সমাপ্ত হলে পিসি বন্ধ করুন",
    "dlg_yes": "হ্যাঁ",
    "dlg_unknown": "অজানা",
    "details_url": "URL:",
    "details_dest": "গন্তব্য:",
    "details_engine": "ইঞ্জিন:",
    "details_job": "কাজের আইডি:",
    # settings dialog
    "settings_title": "সেটিংস",
    "download_folder": "ডাউনলোড ফোল্ডার",
    "browse": "ব্রাউজ",
    "language": "ভাষা",
    "theme": "থিম",
    "save": "সংরক্ষণ",
    # sidebar tree
    "tree_all": "সব ডাউনলোড",
    "tree_categories": "বিভাগসমূহ",
    "tree_status": "অবস্থা",
    "tree_groups": "গ্রুপ",
    "cat_video": "ভিডিও",
    "cat_pictures": "ছবি",
    "cat_music": "মিউজিক",
    "cat_programs": "প্রোগ্রাম",
    "cat_compressed": "সংকুচিত",
    # licence activation gate
    "activation_title": "রিলিও অ্যাক্টিভেশন",
    "activation_app": "রিলিও",
    "activation_tagline": "উইন্ডোজের জন্য ডাউনলোড ম্যানেজার",
    "activation_welcome": (
        "রিলিওতে স্বাগতম! চালিয়ে যেতে আপনার লাইসেন্স কী দিন।"
    ),
    "activation_how": (
        "রিলিও একটি লাইসেন্সযুক্ত অ্যাপ: আপনার কী সর্বোচ্চ ৩টি ডিভাইসে "
        "এই কপিটি চালু করবে। কী দেখতে হয় REELIO1.xxxxxx এর মতো।"
    ),
    "activation_key_label": "লাইসেন্স কী",
    "activation_placeholder": "REELIO1.xxxxxx",
    "activation_paste": "ক্লিপবোর্ড থেকে নিন",
    "activation_buy": "লাইসেন্স কিনুন",
    "activation_activate": "সক্রিয় করুন",
    "activation_quit": "বন্ধ করুন",
    "activation_error_empty": "অনুগ্রহ করে আপনার লাইসেন্স কী দিন।",
    "activation_error_invalid": (
        "কীটি সঠিক নয়। যাচাই করে আবার চেষ্টা করুন।"
    ),
    "activation_error_format": (
        "এটি রিলিওর কী-এর মতো দেখাচ্ছে না — শুরুতে REELIO1. থাকতে হবে।"
    ),
    "activation_error_expired": (
        "এই লাইসেন্স কী-এর মেয়াদ শেষ। নতুন কী নিন।"
    ),
    "activation_error_device_limit": (
        "এই কী ইতিমধ্যে ৩টি ডিভাইসে সক্রিয়। সহায়তার জন্য যোগাযোগ করুন।"
    ),
    "activation_clipboard_empty": (
        "ক্লিপবোর্ড খালি — আগে আপনার কী কপি করুন।"
    ),
    # auto update prompt
    "update_available_title": "আপডেট পাওয়া গেছে!",
    "update_available_msg": (
        "রিলিওর একটি নতুন সংস্করণ ({version}) এসেছে। "
        "এখনই ডাউনলোড করে ইনস্টল করবেন?"
    ),
    "btn_update_now": "ডাউনলোড ও ইনস্টল",
    "btn_later": "পরে",
    "downloading_update": "আপডেট ডাউনলোড হচ্ছে… {percent}%",
    "update_failed": "আপডেট ডাউনলোড করা যায়নি: {error}",
}
