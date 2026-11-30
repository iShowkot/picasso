from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

W, H = A4
INK = colors.HexColor("#1f2430"); MUTE = colors.HexColor("#5b6472"); ACC = colors.HexColor("#2f5bd8")
GRN = colors.HexColor("#1f8a4c"); RED = colors.HexColor("#c2412d"); AMB = colors.HexColor("#b7791f")
LINE = colors.HexColor("#d5dae3"); SOFT = colors.HexColor("#f4f6fb")
M = 20*mm

def footer(k, n):
    k.setFont("Helvetica", 8); k.setFillColor(MUTE)
    k.drawString(M, 11*mm, "picasso  |  github.com/iShowkot/picasso"); k.drawRightString(W-M, 11*mm, "Page %d of 2" % n)

def title(k, y, big, small):
    k.setFillColor(ACC); k.setFont("Helvetica-Bold", 30); k.drawString(M, y, big)
    k.setFillColor(MUTE); k.setFont("Helvetica", 12); k.drawString(M, y-8*mm, small)

def heading(k, y, t):
    k.setFillColor(INK); k.setFont("Helvetica-Bold", 14); k.drawString(M, y, t)
    k.setStrokeColor(LINE); k.setLineWidth(0.8); k.line(M, y-2.5*mm, W-M, y-2.5*mm)

def card(k, y, cmd, say, col=ACC, h=15*mm):
    k.setFillColor(SOFT); k.setStrokeColor(LINE); k.setLineWidth(0.6); k.roundRect(M, y-h, W-2*M, h, 2.5*mm, fill=1, stroke=1)
    k.setFillColor(col); k.roundRect(M, y-h, 2.2*mm, h, 1*mm, fill=1, stroke=0)
    k.setFillColor(INK); k.setFont("Courier-Bold", 12.5); k.drawString(M+7*mm, y-h/2-1.5*mm, cmd)
    k.setFont("Helvetica", 11); k.setFillColor(INK); k.drawString(M+78*mm, y-h/2-1.5*mm, say)
    return y-h-2.5*mm

def step(k, y, n, text, mono=None):
    k.setFillColor(ACC); k.circle(M+4*mm, y+1.3*mm, 4*mm, fill=1, stroke=0)
    k.setFillColor(colors.white); k.setFont("Helvetica-Bold", 11); k.drawCentredString(M+4*mm, y, str(n))
    k.setFillColor(INK); k.setFont("Helvetica", 11); k.drawString(M+12*mm, y, text)
    if mono:
        k.setFillColor(colors.HexColor("#1e222b")); k.roundRect(M+12*mm, y-12*mm, W-2*M-12*mm, 9*mm, 2*mm, fill=1, stroke=0)
        k.setFillColor(colors.white); k.setFont("Courier-Bold", 8.6); k.drawString(M+15*mm, y-8.8*mm, mono)
        return y-20*mm
    return y-10*mm

def pill(k, x, y, w, t, col):
    k.setFillColor(colors.white); k.setStrokeColor(col); k.setLineWidth(1.4); k.roundRect(x, y, w, 12*mm, 6*mm, fill=1, stroke=1)
    k.setFillColor(col); k.setFont("Helvetica-Bold", 11); k.drawCentredString(x+w/2, y+4.2*mm, t)

def arr(k, x1, x2, y, label, col):
    k.setStrokeColor(col); k.setFillColor(col); k.setLineWidth(1.4); k.line(x1, y, x2, y)
    d = 1 if x2 > x1 else -1
    p = k.beginPath(); p.moveTo(x2, y); p.lineTo(x2-d*2.4*mm, y+1.3*mm); p.lineTo(x2-d*2.4*mm, y-1.3*mm); p.close(); k.drawPath(p, fill=1, stroke=0)
    k.setFont("Courier-Bold", 10); k.drawCentredString((x1+x2)/2, y+2*mm, label)

def build(path):
    k = canvas.Canvas(path, pagesize=A4); k.setTitle("picasso - command guide"); k.setAuthor("picasso")
    # ---------- page 1
    title(k, H-30*mm, "picasso", "Make a practice website on your computer. Delete it when you are done.")
    y = H-52*mm; heading(k, y, "Start here"); y -= 11*mm
    y = step(k, y, 1, "Open Terminal. (Press Cmd + Space, type Terminal, press Enter.)")
    y = step(k, y, 2, "Paste this line and press Enter. You only do this once.",
             "curl -fsSL https://raw.githubusercontent.com/iShowkot/picasso/main/install.sh | bash")
    y = step(k, y, 3, "Open a new Terminal tab. Now use the commands below.")
    y -= 4*mm; heading(k, y, "The commands"); y -= 7*mm
    k.setFont("Helvetica", 9.5); k.setFillColor(MUTE)
    k.drawString(M, y, "Change  shop  to any name you like. Use small letters, numbers and dashes only."); y -= 5*mm
    y = card(k, y, "picasso rise jm shop", "Make a Joomla site", GRN)
    y = card(k, y, "picasso rise wp shop", "Make a WordPress site", GRN)
    y = card(k, y, "picasso roll", "Show all my sites", ACC)
    y = card(k, y, "picasso peek shop", "Open a site in the browser", ACC)
    y = card(k, y, "picasso sleep shop", "Pause a site (nothing is lost)", AMB)
    y = card(k, y, "picasso wake shop", "Start a paused site again", AMB)
    y = card(k, y, "picasso burn shop", "Delete a site forever", RED)
    y -= 5*mm; heading(k, y, "How a site lives"); y -= 22*mm
    pill(k, M, y, 34*mm, "no site", MUTE); pill(k, M+68*mm, y, 36*mm, "running", GRN); pill(k, W-M-34*mm, y, 34*mm, "asleep", AMB)
    arr(k, M+36*mm, M+66*mm, y+6*mm, "rise", GRN)
    arr(k, M+106*mm, W-M-36*mm, y+8.5*mm, "sleep", AMB); arr(k, W-M-36*mm, M+106*mm, y+3*mm, "", GRN)
    k.setFillColor(GRN); k.setFont("Courier-Bold", 10); k.drawCentredString((M+106*mm+W-M-36*mm)/2, y-2.5*mm, "wake")
    k.setFillColor(RED); k.setFont("Helvetica", 10); k.drawString(M, y-11*mm, "burn  deletes a site from any state. It cannot be undone.")
    footer(k, 1); k.showPage()
    # ---------- page 2
    title(k, H-30*mm, "A little more", "You do not need this page on day one.")
    y = H-52*mm; heading(k, y, "More commands"); y -= 6*mm
    for cmd, say, col in [("picasso rise dr shop", "Make a Drupal site (finish in the browser)", GRN), ("picasso live", "A list that refreshes by itself", ACC),
                          ("picasso guide", "Open this guide", ACC), ("picasso update", "Get the newest picasso", ACC),
                          ("picasso help", "Show every command and option", ACC), ("picasso scorch", "Delete ALL sites (asks first)", RED)]:
        y = card(k, y, cmd, say, col, h=12.5*mm)
    y -= 5*mm; heading(k, y, "Good to know"); y -= 9*mm
    def line(b, t):
        nonlocal y
        k.setFillColor(INK); k.setFont("Helvetica-Bold", 10.5); k.drawString(M, y, b)
        k.setFont("Helvetica", 10.5); k.drawString(M+44*mm, y, t); y -= 7.5*mm
    line("Login", "Sites open already logged in.  User: admin   Password: Admin#Test12345")
    line("Product zips", "Keep them anywhere in Downloads. The newest build is used.")
    line("Pro plugins", "Tutor LMS, Kirki and Growfund also install their Pro zip.")
    line("WordPress plugins", "picasso asks which plugins you want. Type the numbers, press Enter.")
    line("After a restart", "Sites are asleep after your computer restarts. Use wake.")
    line("One name, one site", "Two sites cannot share a name, even Joomla and WordPress.")
    y -= 4*mm; heading(k, y, "If you get stuck"); y -= 9*mm
    def fix(a, b):
        nonlocal y
        k.setFillColor(RED); k.setFont("Helvetica-Bold", 10.5); k.drawString(M, y, a)
        k.setFillColor(INK); k.setFont("Helvetica", 10.5); k.drawString(M+6*mm, y-5.5*mm, b); y -= 12.5*mm
    fix("\"Docker isn't running\"", "Open the Docker app, wait a minute, then run the command again.")
    fix("\"Docker isn't installed\"", "Answer Y. picasso installs it. Docker asks for your Mac password once.")
    fix("\"lowercase letters, numbers and dashes only\"", "Use a simpler name:  nike  not  Nike.  No spaces.")
    fix("\"already exists\"", "Pick a different name, or burn the old site first.")
    fix("\"command not found\"", "Open a new Terminal tab. Still stuck? Do step 2 on page 1 again.")
    footer(k, 2); k.save()

import os
build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "picasso-command-guide.pdf"))
