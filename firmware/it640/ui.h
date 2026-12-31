/* The buttons, the Save panel with its keyboard and the Load panel, made with LVGL 9. Everything is gray on white, because gray
   needs only 2 pulses. What is pressed or chosen is white on gray. No Arduino code in here: the PC test runs it too.

   FileStore: exists(name), list(each), save(sketch, name), startLoad(sketch, name), see store.h. */
#pragma once
#include <lvgl.h>
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include "sketch.h"

template <class FileStore> class Ui {
public:
  void begin(Sketch &s, FileStore &f, uint32_t (*millisFn)()) {
    sk = &s; files = &f;
    lv_init(); lv_tick_set_cb(millisFn);
    lv_display_t *d = lv_display_create(CW, CH);
    lv_display_set_user_data(d, this);
    lv_display_set_color_format(d, LV_COLOR_FORMAT_L8);
    lv_display_set_buffers(d, drawBuf, nullptr, sizeof(drawBuf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(d, [](lv_display_t *d, const lv_area_t *a, uint8_t *px) {
      ((Ui *)lv_display_get_user_data(d))->flush(*a, px); lv_display_flush_ready(d);
    });
    lv_indev_t *in = lv_indev_create();
    lv_indev_set_type(in, LV_INDEV_TYPE_POINTER); lv_indev_set_user_data(in, this);
    lv_indev_set_scroll_limit(in, 20);        // a pen tap wobbles a little
    lv_indev_set_read_cb(in, [](lv_indev_t *i, lv_indev_data_t *r) {
      Ui *u = (Ui *)lv_indev_get_user_data(i);
      u->sk->popTouch(u->last);               // one per call, so that LVGL sees every tap
      r->point.x = u->last.x; r->point.y = u->last.y;
      r->state = u->last.down ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
      r->continue_reading = u->sk->moreTouches();
    });
    makeStyles();
    lv_obj_t *scr = lv_screen_active(); plain(scr);
    lv_obj_t *bar = lv_obj_create(scr); plain(bar);
    lv_obj_set_size(bar, CW, TOOLBAR_H); lv_obj_set_style_border_side(bar, LV_BORDER_SIDE_BOTTOM, 0); lv_obj_set_style_border_width(bar, 2, 0);
    static const char *const names[5] = {"Save", "Load", "Undo", "Redo", "Clear"};
    for (int i = 0; i < 5; i++) {
      tools[i] = button(bar, names[i], [](lv_event_t *e) { Ui *u = self(e); u->tool(lv_obj_get_index((lv_obj_t *)lv_event_get_current_target(e))); });
      lv_obj_set_size(tools[i], 168, 54); lv_obj_set_pos(tools[i], 12 + i * 182, 7);
    }
    refreshTools(); lv_refr_now(nullptr);
  }
  void run() { lv_timer_handler(); refreshTools(); }

private:
  static const int PAD = 16, MAX_FILES = 100, NAME = 24, ROW = 56;
  Sketch *sk = nullptr; FileStore *files = nullptr;
  Touch last = {0, 0, false};
  lv_obj_t *tools[5] = {}, *panel = nullptr, *input = nullptr, *note = nullptr, *go = nullptr, *rows = nullptr;
  lv_style_t box, pressed, faded;
  char names[MAX_FILES][NAME + 1], askedFor[NAME + 1] = ""; const char *map[2 * MAX_FILES]; int nNames = 0;
  alignas(4) uint8_t drawBuf[CW * 24];

  static Ui *self(lv_event_t *e) { return (Ui *)lv_event_get_user_data(e); }
  static lv_color_t gray() { return lv_color_hex(0x808080); }

  void flush(const lv_area_t &a, const uint8_t *px) {
    const int stride = lv_draw_buf_width_to_stride(lv_area_get_width(&a), LV_COLOR_FORMAT_L8);
    for (int y = a.y1; y <= a.y2; y++, px += stride) for (int x = a.x1; x <= a.x2; x++) {
      const uint8_t v = px[x - a.x1];
      sk->canvas.setUi(x, y, v < 64 ? BLACK : v < 192 ? GRAY : WHITE);
    }
  }

  // ---- looks ----
  void makeStyles() {
    lv_style_init(&box); lv_style_set_bg_color(&box, lv_color_white()); lv_style_set_bg_opa(&box, LV_OPA_COVER);
    lv_style_set_border_color(&box, gray()); lv_style_set_border_width(&box, 2); lv_style_set_radius(&box, 8);
    lv_style_set_text_color(&box, gray()); lv_style_set_text_font(&box, &lv_font_montserrat_28);
    lv_style_init(&pressed); lv_style_set_bg_color(&pressed, gray()); lv_style_set_text_color(&pressed, lv_color_white());
    lv_style_init(&faded); lv_style_set_border_width(&faded, 0);
  }
  void plain(lv_obj_t *o) {
    lv_obj_remove_style_all(o); lv_obj_add_style(o, &box, 0);
    lv_obj_set_style_border_width(o, 0, 0); lv_obj_set_style_radius(o, 0, 0); lv_obj_set_scrollable(o, false);
  }
  lv_obj_t *button(lv_obj_t *parent, const char *text, lv_event_cb_t cb) {
    lv_obj_t *b = lv_button_create(parent); lv_obj_remove_style_all(b);
    lv_obj_add_style(b, &box, 0); lv_obj_add_style(b, &pressed, LV_STATE_PRESSED); lv_obj_add_style(b, &faded, LV_STATE_DISABLED);
    lv_obj_t *l = lv_label_create(b); lv_label_set_text_static(l, text); lv_obj_center(l);
    lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, this);
    return b;
  }
  void keys(lv_obj_t *o) {                    // keyboard and file list
    lv_obj_remove_style_all(o); lv_obj_add_style(o, &box, 0); lv_obj_set_style_border_width(o, 0, 0);
    lv_obj_add_style(o, &box, LV_PART_ITEMS);
    lv_obj_add_style(o, &pressed, (lv_style_selector_t)LV_PART_ITEMS | (lv_style_selector_t)LV_STATE_PRESSED);
  }
  static void enable(lv_obj_t *o, bool on) { if (lv_obj_has_state(o, LV_STATE_DISABLED) == on) { if (on) lv_obj_remove_state(o, LV_STATE_DISABLED); else lv_obj_add_state(o, LV_STATE_DISABLED); } }
  void refreshTools() { enable(tools[2], sk->canUndo()); enable(tools[3], sk->canRedo()); }

  // ---- toolbar ----
  void tool(int i) {
    if (panel) return;
    if (i == 0) openSave(); else if (i == 1) openLoad(); else if (i == 2) sk->undo(); else if (i == 3) sk->redo(); else sk->clear();
  }

  // ---- panels ----
  void openPanel(const char *title, int w, int h, const char *action, lv_event_cb_t cb) {
    panel = lv_obj_create(lv_screen_active()); lv_obj_remove_style_all(panel); lv_obj_add_style(panel, &box, 0);
    lv_obj_set_scrollable(panel, false); lv_obj_set_style_radius(panel, 0, 0); lv_obj_set_style_border_width(panel, 4, 0);
    lv_obj_set_size(panel, w, h); lv_obj_set_pos(panel, (CW - w) / 2 & ~7, TOOLBAR_H + 24);
    lv_obj_t *l = lv_label_create(panel); lv_label_set_text_static(l, title); lv_obj_set_pos(l, PAD, 24);
    lv_obj_t *cancel = button(panel, "Cancel", [](lv_event_t *e) { self(e)->closeSoon(); });
    lv_obj_set_size(cancel, 150, 54); lv_obj_align(cancel, LV_ALIGN_TOP_RIGHT, -PAD, 12);
    go = button(panel, action, cb);
    lv_obj_set_size(go, 150, 54); lv_obj_align(go, LV_ALIGN_TOP_RIGHT, -PAD - 166, 12);
    note = lv_label_create(panel); lv_label_set_text_static(note, ""); lv_obj_set_width(note, w - 2 * PAD - 8); lv_label_set_long_mode(note, LV_LABEL_LONG_MODE_DOTS);
  }
  void showPanel() {
    lv_refr_now(nullptr);                     // draw it first, then uncover it
    lv_area_t a; lv_obj_get_coords(panel, &a);
    Rect r; r.add(a.x1, a.y1, a.x2 + 1, a.y2 + 1); sk->canvas.setPanel(r);
  }
  void closeSoon() {                          // not from inside its own button's event
    sk->canvas.setPanel(Rect()); sk->needClean = true;
    lv_obj_delete_async(panel); panel = input = note = go = rows = nullptr;
  }

  // ---- Save ----
  void openSave() {
    openPanel("Save as", 880, 536, "Save", [](lv_event_t *e) { self(e)->doSave(); });
    input = lv_textarea_create(panel); lv_obj_remove_style_all(input); lv_obj_add_style(input, &box, 0);
    lv_textarea_set_one_line(input, true); lv_textarea_set_max_length(input, NAME);
    lv_textarea_set_accepted_chars(input, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ");
    lv_obj_set_style_pad_all(input, 12, 0); lv_obj_set_size(input, 880 - 2 * PAD - 8, 60); lv_obj_set_pos(input, PAD, 82);
    lv_obj_set_style_border_color(input, gray(), LV_PART_CURSOR); lv_obj_set_style_border_width(input, 3, LV_PART_CURSOR);
    lv_obj_set_style_border_side(input, LV_BORDER_SIDE_LEFT, LV_PART_CURSOR); lv_obj_set_style_anim_duration(input, 0, LV_PART_CURSOR);   // no blinking
    lv_obj_set_pos(note, PAD, 150);
    char name[NAME + 1]; int n = 1; do snprintf(name, sizeof(name), "drawing %d", n); while (files->exists(name) && ++n < 1000);
    lv_textarea_set_text(input, name); askedFor[0] = 0;
    lv_obj_add_event_cb(input, [](lv_event_t *e) { Ui *u = self(e); u->askedFor[0] = 0; lv_label_set_text_static(u->note, ""); }, LV_EVENT_VALUE_CHANGED, this);
    lv_obj_t *kb = lv_keyboard_create(panel); keys(kb);
    lv_obj_set_style_pad_gap(kb, 6, 0);
    lv_obj_set_size(kb, 880 - 2 * PAD - 8, 320); lv_obj_align(kb, LV_ALIGN_TOP_LEFT, PAD, 192);
    // only keys that a file name can have
    #define KEYS(a, b, c, shift) {"1", "2", "3", "4", "5", "6", "7", "8", "9", "0", LV_SYMBOL_BACKSPACE, "\n", a, "\n", b, "\n", c, "-", "_", "\n", shift, " ", LV_SYMBOL_LEFT, LV_SYMBOL_RIGHT, ""}
    #define ROW_(...) __VA_ARGS__
    static const char *const lower[] = KEYS(ROW_("q", "w", "e", "r", "t", "y", "u", "i", "o", "p"), ROW_("a", "s", "d", "f", "g", "h", "j", "k", "l"), ROW_("z", "x", "c", "v", "b", "n", "m"), "ABC");
    static const char *const upper[] = KEYS(ROW_("Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"), ROW_("A", "S", "D", "F", "G", "H", "J", "K", "L"), ROW_("Z", "X", "C", "V", "B", "N", "M"), "abc");
    static lv_buttonmatrix_ctrl_t widths[11 + 10 + 9 + 9 + 4];
    for (auto &w : widths) w = (lv_buttonmatrix_ctrl_t)1;
    widths[10] = widths[39] = widths[41] = widths[42] = (lv_buttonmatrix_ctrl_t)2; widths[40] = (lv_buttonmatrix_ctrl_t)5;
    lv_keyboard_set_map(kb, LV_KEYBOARD_MODE_TEXT_LOWER, lower, widths); lv_keyboard_set_map(kb, LV_KEYBOARD_MODE_TEXT_UPPER, upper, widths);
    lv_keyboard_set_textarea(kb, input); lv_obj_add_state(input, LV_STATE_FOCUSED);
    showPanel();
  }
  void doSave() {
    if (!panel || !input) return;
    char name[NAME + 1]; snprintf(name, sizeof(name), "%s", lv_textarea_get_text(input));
    char *s = name; while (*s == ' ') s++;
    for (int n = strlen(s); n && s[n - 1] == ' ';) s[--n] = 0;
    if (!*s) { lv_label_set_text_static(note, "Please enter a name."); return; }
    if (files->exists(s) && strcmp(askedFor, s)) {
      snprintf(askedFor, sizeof(askedFor), "%s", s);
      lv_label_set_text_static(note, "This name exists. Press Save again to replace it."); return;
    }
    if (files->save(*sk, s)) closeSoon(); else lv_label_set_text_static(note, "Could not save.");
  }

  // ---- Load ----
  void openLoad() {
    openPanel("Load", 640, 560, "Load", [](lv_event_t *e) { self(e)->doLoad(); });
    enable(go, false);
    nNames = 0; bool all = true;
    files->list([&](const char *n) { if (nNames < MAX_FILES) snprintf(names[nNames++], NAME + 1, "%s", n); else all = false; });
    qsort(names, nNames, NAME + 1, [](const void *a, const void *b) {
      const char *p = (const char *)a, *q = (const char *)b;
      for (; *p && tolower(*p) == tolower(*q); p++, q++) {}
      return tolower(*p) - tolower(*q);
    });
    lv_obj_set_pos(note, PAD, 82);
    lv_label_set_text_static(note, !nNames ? "No saved drawings yet." : all ? "Select a drawing." : "Select a drawing (first 100 shown).");
    if (nNames) {
      for (int i = 0; i < nNames; i++) { map[2 * i] = names[i]; map[2 * i + 1] = i + 1 < nNames ? "\n" : ""; }
      lv_obj_t *area = lv_obj_create(panel); lv_obj_remove_style_all(area);
      lv_obj_set_size(area, 640 - 2 * PAD - 8, 560 - 124 - PAD - 8); lv_obj_set_pos(area, PAD, 124);
      lv_obj_set_scroll_momentum(area, false); lv_obj_set_scroll_elastic(area, false); lv_obj_set_scroll_dir(area, LV_DIR_VER);
      lv_obj_set_style_bg_color(area, gray(), LV_PART_SCROLLBAR); lv_obj_set_style_bg_opa(area, LV_OPA_COVER, LV_PART_SCROLLBAR); lv_obj_set_style_width(area, 10, LV_PART_SCROLLBAR);
      rows = lv_buttonmatrix_create(area); keys(rows);
      lv_obj_add_style(rows, &pressed, (lv_style_selector_t)LV_PART_ITEMS | (lv_style_selector_t)LV_STATE_CHECKED);
      lv_obj_set_style_pad_row(rows, 8, 0); lv_obj_set_size(rows, 640 - 2 * PAD - 32, nNames * ROW - 8);
      lv_buttonmatrix_set_map(rows, map); lv_buttonmatrix_set_button_ctrl_all(rows, LV_BUTTONMATRIX_CTRL_CHECKABLE); lv_buttonmatrix_set_button_ctrl_all(rows, LV_BUTTONMATRIX_CTRL_CLICK_TRIG); lv_buttonmatrix_set_one_checked(rows, true);
      lv_obj_add_event_cb(rows, [](lv_event_t *e) { Ui *u = self(e); enable(u->go, u->chosen() >= 0); }, LV_EVENT_VALUE_CHANGED, this);
    }
    showPanel();
  }
  int chosen() const { for (int i = 0; rows && i < nNames; i++) if (lv_buttonmatrix_has_button_ctrl(rows, i, LV_BUTTONMATRIX_CTRL_CHECKED)) return i; return -1; }
  void doLoad() {
    const int i = chosen(); if (i < 0) return;
    if (!files->startLoad(*sk, names[i])) { lv_label_set_text_static(note, "Could not read this drawing."); return; }
    // keep what is on the screen; an empty page has nothing to keep and must not replace a useful backup
    if (!sk->blank() && !files->save(*sk, "autobackup")) { sk->cancelLoad(); lv_label_set_text_static(note, "Not loaded: could not write the autobackup."); return; }
    sk->finishLoad(); closeSoon();
  }
};
