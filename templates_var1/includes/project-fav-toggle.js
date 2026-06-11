<script>
  document.addEventListener("DOMContentLoaded", () => {
    const isFavoritesPage = document.body.dataset.page === "favorites";

    document.querySelectorAll(".project-fav-icon").forEach(button => {
      button.addEventListener("click", async (e) => {
        e.preventDefault();

        const projectId = button.dataset.projectId;
        const isFav = button.dataset.fav === "true";
        button.disabled = true;
        try {
          const response = await fetch(`/projects/${projectId}/toggle-favorite/`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": getCookie("csrftoken")
            },
            body: JSON.stringify({})
          });

          if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
          }

          if (isFavoritesPage && isFav) {
            const card = button.closest(".project-card");
            card.remove();

            if (document.querySelectorAll(".project-card").length === 0) {
              window.location.reload();
            }
          } else {
            const nextIsFavorite = !isFav;
            button.classList.toggle("favorite", nextIsFavorite);
            button.classList.toggle("not-favorite", !nextIsFavorite);
            button.dataset.fav = String(nextIsFavorite);
            const label = nextIsFavorite
              ? "Удалить из избранного"
              : "Добавить в избранное";
            button.title = label;
            button.setAttribute("aria-label", label);
          }
        } catch (error) {
          console.error("Ошибка при обновлении избранного:", error);
          if (window.toast) {
            window.toast("Ошибка при обновлении избранного", { type: "error" });
          } else {
            alert("Ошибка при обновлении избранного");
          }
        } finally {
          if (button.isConnected) {
            button.disabled = false;
          }
        }
      });
    });
  });

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
      const cookies = document.cookie.split(";");
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === name + "=") {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }
</script>
