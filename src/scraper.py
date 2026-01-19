"""
Facebook Scraper - Connecteur Principal
=======================================
Scraper Facebook avec Selenium.
"""

import os
import time
import random
import hashlib
import requests
from typing import List, Optional, Generator

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

from src.models import Post, Comment
from src.logger import LoggerMixin
from src.exceptions import LoginError, ScrapingError
from config import get_config


class FacebookScraper(LoggerMixin):
    """Scraper Facebook avec Selenium."""

    def __init__(self, headless: bool = None):
        config = get_config()
        self.email = config.facebook.email
        self.password = config.facebook.password
        self.images_folder = config.scraper.images_folder
        self.max_comments = config.scraper.max_comments

        # Headless depuis config ou paramètre
        self.headless = headless if headless is not None else config.scraper.headless

        self.driver = None
        self.wait = None
        self.posts_data: List[dict] = []
        self.processed_texts: set = set()
        self.current_scroll_position = 0

        if not os.path.exists(self.images_folder):
            os.makedirs(self.images_folder)

    def setup_driver(self):
        """Configurer Chrome SANS POPUPS."""
        self.logger.info("Configuration Chrome (sans popups)...")

        options = Options()

        # Options de base
        options.add_argument("--start-maximized")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--lang=fr-FR")
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        # Désactiver toutes les popups Chrome
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-save-password-bubble")
        options.add_argument("--disable-translate")

        # Préférences complètes
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.password_manager_leak_detection": False,
            "profile.default_content_setting_values.notifications": 2,
            "translate_enabled": False,
            "translate": {"enabled": False},
            "autofill.profile_enabled": False,
            "autofill.credit_card_enabled": False,
            "search.suggest_enabled": False,
            "download.prompt_for_download": False,
        }
        options.add_experimental_option("prefs", prefs)
        options.add_experimental_option(
            "excludeSwitches", ["enable-automation", "enable-logging"]
        )
        options.add_experimental_option("useAutomationExtension", False)

        if self.headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")

        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 15)

        self.driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        self.logger.info("Chrome configuré")

    def human_delay(self, min_sec=1, max_sec=3):
        time.sleep(random.uniform(min_sec, max_sec))

    def human_type(self, element, text):
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))

    def close_all_popups(self):
        """Fermer TOUTES les popups."""
        try:
            body = self.driver.find_element(By.TAG_NAME, "body")
            for _ in range(3):
                body.send_keys(Keys.ESCAPE)
                time.sleep(0.2)

            close_xpaths = [
                "//button[contains(text(), 'Non')]",
                "//button[contains(text(), 'Jamais')]",
                "//button[contains(text(), 'Plus tard')]",
                "//button[contains(text(), 'Never')]",
                "//button[contains(text(), 'No thanks')]",
                "//div[@aria-label='Fermer']",
                "//div[@aria-label='Close']",
                "//button[@aria-label='Fermer']",
                "//button[@aria-label='Close']",
            ]

            for xpath in close_xpaths:
                try:
                    btns = self.driver.find_elements(By.XPATH, xpath)
                    for btn in btns:
                        if btn.is_displayed():
                            btn.click()
                            time.sleep(0.3)
                except:
                    continue

            self.driver.execute_script("document.body.click();")
        except:
            pass

    def login(self) -> bool:
        """Connexion Facebook."""
        if not self.email or not self.password:
            self.logger.error("Identifiants Facebook non configurés")
            raise LoginError("FACEBOOK_EMAIL et FACEBOOK_PASSWORD requis")

        self.logger.info("Connexion Facebook...")

        try:
            self.driver.get("https://www.facebook.com")
            self.human_delay(2, 4)

            # Cookies
            try:
                cookie_btn = self.wait.until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[@data-cookiebanner='accept_button']")
                    )
                )
                cookie_btn.click()
                self.human_delay(1, 2)
            except:
                pass

            # Email
            email_field = self.wait.until(
                EC.presence_of_element_located((By.ID, "email"))
            )
            self.human_type(email_field, self.email)

            # Password
            pass_field = self.driver.find_element(By.ID, "pass")
            self.human_type(pass_field, self.password)

            # Login
            login_btn = self.driver.find_element(By.NAME, "login")
            login_btn.click()

            self.human_delay(5, 8)

            self.logger.info("Fermeture des popups...")
            self.close_all_popups()
            time.sleep(1)
            self.close_all_popups()

            if "login" in self.driver.current_url.lower():
                self.logger.error("Échec connexion")
                return False

            self.logger.info("Connecté à Facebook")
            return True

        except Exception as e:
            self.logger.error(f"Erreur login: {e}")
            return False

    def is_modal_open(self) -> bool:
        """Vérifie si une modal est ouverte."""
        try:
            dialogs = self.driver.find_elements(By.XPATH, "//div[@role='dialog']")
            for d in dialogs:
                if d.is_displayed():
                    return True
            if "/photo" in self.driver.current_url:
                return True
        except:
            pass
        return False

    def close_any_modal(self) -> bool:
        """Fermer n'importe quelle modal."""
        for _ in range(3):
            try:
                if "/photo" in self.driver.current_url:
                    self.driver.back()
                    time.sleep(1)
                    continue

                self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
                time.sleep(0.5)

                if not self.is_modal_open():
                    return True

                close_btns = self.driver.find_elements(
                    By.XPATH, "//div[@aria-label='Fermer' or @aria-label='Close']"
                )
                for btn in close_btns:
                    if btn.is_displayed():
                        btn.click()
                        time.sleep(0.5)
                        break
            except:
                continue

        return not self.is_modal_open()

    def scroll_to_next_post(self):
        """Scroll vers le prochain post."""
        self.current_scroll_position += 500
        self.driver.execute_script(
            f"window.scrollTo(0, {self.current_scroll_position});"
        )
        time.sleep(1)
        self.close_all_popups()

    def find_comment_button_in_viewport(self):
        """Trouver le bouton commentaires visible."""
        try:
            xpaths = [
                "//span[contains(text(), 'commentaire')]",
                "//span[contains(text(), 'comment')]",
            ]

            viewport_height = self.driver.execute_script("return window.innerHeight")
            scroll_top = self.driver.execute_script("return window.pageYOffset")

            for xpath in xpaths:
                elements = self.driver.find_elements(By.XPATH, xpath)
                for elem in elements:
                    try:
                        elem_y = elem.location["y"]
                        if scroll_top < elem_y < scroll_top + viewport_height:
                            return elem
                    except:
                        continue
        except:
            pass
        return None

    def click_comment_button(self, button) -> bool:
        """Cliquer sur le bouton commentaires."""
        try:
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", button
            )
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", button)
            time.sleep(1.5)
            return self.is_modal_open()
        except:
            return False

    def expand_modal_content(self) -> dict:
        """Étendre le contenu de la modal."""
        expanded = {"voir_plus": 0, "comments": 0}

        try:
            for _ in range(3):
                try:
                    btns = self.driver.find_elements(
                        By.XPATH,
                        "//div[@role='dialog']//div[@role='button'][contains(translate(text(), 'VP', 'vp'), 'voir plus')]",
                    )
                    for btn in btns:
                        if btn.is_displayed():
                            self.driver.execute_script("arguments[0].click();", btn)
                            expanded["voir_plus"] += 1
                            time.sleep(0.3)
                except:
                    pass

            for _ in range(5):
                try:
                    btns = self.driver.find_elements(
                        By.XPATH,
                        "//div[@role='dialog']//div[@role='button'][contains(text(), 'commentaire') or contains(text(), 'Afficher')]",
                    )
                    clicked = False
                    for btn in btns:
                        text = btn.text.lower()
                        if text.strip() not in ["commenter", "comment"]:
                            if btn.is_displayed():
                                self.driver.execute_script("arguments[0].click();", btn)
                                expanded["comments"] += 1
                                clicked = True
                                time.sleep(0.5)
                                break
                    if not clicked:
                        break
                except:
                    break
        except:
            pass

        return expanded

    def extract_from_modal(self) -> dict:
        """Extraire les données de la modal."""
        data = {"author": None, "text": None, "image_url": None, "comments": []}

        try:
            time.sleep(1)
            modal = self.driver.find_element(By.XPATH, "//div[@role='dialog']")
            soup = BeautifulSoup(modal.get_attribute("outerHTML"), "html.parser")

            # Auteur
            for strong in soup.find_all("strong")[:3]:
                text = strong.get_text(strip=True)
                if text and 2 < len(text) < 50:
                    data["author"] = text
                    break

            # Texte
            best_text = ""
            for div in soup.find_all("div", {"dir": "auto"}):
                text = div.get_text(strip=True)
                if len(text) > len(best_text) and len(text) > 20:
                    if not any(
                        x in text.lower() for x in ["voir plus", "j'aime", "commenter"]
                    ):
                        best_text = text
            data["text"] = best_text

            # Image
            for img in soup.find_all("img"):
                src = img.get("src", "")
                if "scontent" in src and "emoji" not in src.lower():
                    data["image_url"] = src
                    break

            # Commentaires
            seen = set()
            for div in soup.find_all("div", {"dir": "auto"}):
                if len(data["comments"]) >= self.max_comments:
                    break
                text = div.get_text(strip=True)
                if not text or len(text) < 5 or text == data["text"]:
                    continue
                if any(
                    x in text.lower()
                    for x in ["voir plus", "j'aime", "répondre", "commenter"]
                ):
                    continue
                if text in seen:
                    continue
                seen.add(text)
                data["comments"].append({"text": text, "length": len(text)})

        except Exception as e:
            self.logger.warning(f"Erreur extraction: {e}")

        return data

    def download_image(self, url: str, post_id: str) -> Optional[str]:
        """Télécharger image."""
        if not url:
            return None
        try:
            filepath = os.path.join(self.images_folder, f"{post_id}.jpg")
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                with open(filepath, "wb") as f:
                    f.write(response.content)
                return filepath
        except:
            pass
        return None

    def generate_post_id(self, text: str) -> str:
        """Générer ID unique."""
        normalized = (text or "")[:200].lower()
        return hashlib.md5(normalized.encode()).hexdigest()[:16]

    def search(
        self, query: str, max_posts: int = 50, download_images: bool = True
    ) -> Generator[Post, None, None]:
        """Scraping principal - retourne un générateur de Posts."""

        self.logger.info(f"Requête: {query}")
        self.logger.info(f"Max posts: {max_posts}")

        try:
            self.setup_driver()

            if not self.login():
                return

            # Recherche
            self.logger.info(f"Recherche: {query}")
            search_url = (
                f"https://www.facebook.com/search/posts?q={query.replace(' ', '+')}"
            )
            self.driver.get(search_url)
            self.human_delay(4, 6)
            self.close_all_popups()

            # Scraping
            posts_collected = 0
            attempts = 0
            max_attempts = max_posts * 10
            failures = 0

            while posts_collected < max_posts and attempts < max_attempts:
                attempts += 1

                self.close_all_popups()
                if self.is_modal_open():
                    self.close_any_modal()
                    time.sleep(0.5)

                btn = self.find_comment_button_in_viewport()

                if not btn:
                    self.scroll_to_next_post()
                    failures += 1
                    if failures > 15:
                        self.logger.warning("Trop d'échecs, arrêt")
                        break
                    continue

                if not self.click_comment_button(btn):
                    self.scroll_to_next_post()
                    continue

                if "/photo" in self.driver.current_url:
                    self.close_any_modal()
                    self.scroll_to_next_post()
                    continue

                self.expand_modal_content()
                data = self.extract_from_modal()

                if not data["text"] or len(data["text"]) < 20:
                    self.close_any_modal()
                    self.scroll_to_next_post()
                    continue

                post_id = self.generate_post_id(data["text"])
                if post_id in self.processed_texts:
                    self.close_any_modal()
                    self.scroll_to_next_post()
                    continue

                self.processed_texts.add(post_id)
                failures = 0

                # Image
                image_path = None
                if download_images and data["image_url"]:
                    image_path = self.download_image(data["image_url"], post_id)

                self.close_any_modal()

                # Créer le Post
                comments = [
                    Comment(text=c["text"], length=c["length"])
                    for c in data["comments"]
                ]

                post = Post(
                    id=post_id,
                    author=data["author"],
                    text=data["text"],
                    image_url=data["image_url"],
                    image_path=image_path,
                    comments=comments,
                    comments_count=len(comments),
                    search_query=query,
                )

                posts_collected += 1
                self.logger.info(
                    f"Post #{posts_collected}: {data['author']} ({len(comments)} commentaires)"
                )

                yield post

                self.scroll_to_next_post()
                self.human_delay(1, 2)

            self.logger.info(f"Total: {posts_collected} posts")

        except Exception as e:
            self.logger.error(f"Erreur: {e}")
            raise ScrapingError(str(e))

        finally:
            self.close()

    def close(self):
        """Fermer le navigateur."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
