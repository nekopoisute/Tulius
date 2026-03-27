// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::process::Command;
use std::path::PathBuf;

fn main() {
    let backend_dir = if cfg!(debug_assertions) {
        PathBuf::from("backend")
    } else {
        PathBuf::from("backend")
    };

    let _child = Command::new("python")
        .arg("-m")
        .arg("backend.main")
        .current_dir(std::env::current_dir().unwrap_or_default())
        .spawn()
        .expect("无法启动 Python 后端");

    tauri_app_lib::run()
}
