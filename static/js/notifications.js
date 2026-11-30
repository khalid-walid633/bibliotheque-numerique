document.addEventListener("DOMContentLoaded", () => {
    const badge = document.getElementById("notificationBadge");
    const list = document.getElementById("notificationList");
    const toggle = document.getElementById("notificationToggle");
    const markAllButton = document.getElementById("markAllNotificationsRead");

    if (!badge || !list || !toggle || !markAllButton) {
        return;
    }

    const API_BASE = "/api/notifications/";

    function getCookie(name) {
        const cookies = document.cookie ? document.cookie.split(";") : [];

        for (const cookie of cookies) {
            const item = cookie.trim();

            if (item.startsWith(name + "=")) {
                return decodeURIComponent(item.substring(name.length + 1));
            }
        }

        return "";
    }

    function afficherCompteur(nombre) {
        const valeur = Number(nombre) || 0;

        badge.textContent = valeur > 99 ? "99+" : String(valeur);
        badge.hidden = valeur <= 0;
    }

    function afficherMessage(message) {
        list.replaceChildren();

        const element = document.createElement("div");
        element.className = "notification-empty";
        element.textContent = message;

        list.appendChild(element);
    }

    function formaterDate(dateString) {
        if (!dateString) {
            return "";
        }

        const date = new Date(dateString);

        if (Number.isNaN(date.getTime())) {
            return "";
        }

        return date.toLocaleString("fr-FR", {
            dateStyle: "short",
            timeStyle: "short"
        });
    }

    function afficherNotifications(notifications) {
        list.replaceChildren();

        if (!notifications.length) {
            afficherMessage("Aucune notification.");
            return;
        }

        notifications.forEach((notification) => {
            const item = document.createElement("button");
            item.type = "button";
            item.className = "notification-item";

            if (!notification.est_lue) {
                item.classList.add("unread");
            }

            const titre = document.createElement("span");
            titre.className = "notification-item-title";
            titre.textContent = notification.titre || "Notification";

            const message = document.createElement("span");
            message.className = "notification-item-message";
            message.textContent = notification.message || "";

            const date = document.createElement("span");
            date.className = "notification-item-date";
            date.textContent = formaterDate(notification.date_creation);

            item.append(titre, message, date);

            item.addEventListener("click", async () => {
                if (notification.est_lue) {
                    return;
                }

                try {
                    const response = await fetch(
                        `${API_BASE}${notification.id}/marquer-lu/`,
                        {
                            method: "POST",
                            headers: {
                                "X-CSRFToken": getCookie("csrftoken"),
                                "X-Requested-With": "XMLHttpRequest"
                            },
                            credentials: "same-origin"
                        }
                    );

                    if (!response.ok) {
                        throw new Error("Impossible de marquer la notification comme lue.");
                    }

                    notification.est_lue = true;
                    item.classList.remove("unread");
                    await chargerCompteur();
                } catch (error) {
                    console.error(error);
                }
            });

            list.appendChild(item);
        });
    }

    async function chargerCompteur() {
        try {
            const response = await fetch(`${API_BASE}non-lues/`, {
                credentials: "same-origin"
            });

            if (!response.ok) {
                return;
            }

            const data = await response.json();
            afficherCompteur(data.nombre_non_lues);
        } catch (error) {
            console.error("Erreur de chargement du compteur :", error);
        }
    }

    async function chargerNotifications() {
        afficherMessage("Chargement des notifications…");

        try {
            const response = await fetch(API_BASE, {
                credentials: "same-origin"
            });

            if (!response.ok) {
                afficherMessage("Impossible de charger les notifications.");
                return;
            }

            const data = await response.json();
            const notifications = Array.isArray(data) ? data : (data.results || []);

            afficherNotifications(notifications);
            await chargerCompteur();
        } catch (error) {
            console.error("Erreur de chargement des notifications :", error);
            afficherMessage("Erreur lors du chargement des notifications.");
        }
    }

    markAllButton.addEventListener("click", async () => {
        try {
            const response = await fetch(`${API_BASE}tout-marquer-lu/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCookie("csrftoken"),
                    "X-Requested-With": "XMLHttpRequest"
                },
                credentials: "same-origin"
            });

            if (!response.ok) {
                throw new Error("Impossible de marquer les notifications comme lues.");
            }

            await chargerNotifications();
        } catch (error) {
            console.error(error);
        }
    });

    toggle.addEventListener("click", chargerNotifications);

    chargerCompteur();
});