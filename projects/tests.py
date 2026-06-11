from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Project


User = get_user_model()
PASSWORD = "password"


class ProjectVariantOneTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password=PASSWORD,
            name="User",
            surname="One",
        )
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password=PASSWORD,
            name="Project",
            surname="Owner",
        )
        self.project = Project.objects.create(name="Favorite project", owner=self.owner)

    def test_guest_cannot_open_favorites_or_toggle_favorite(self):
        favorites_url = reverse("projects:favorites")
        toggle_url = reverse("projects:toggle_favorite", args=[self.project.id])

        self.assertRedirects(
            self.client.get(favorites_url),
            f"{reverse('users:login')}?next={favorites_url}",
        )
        self.assertRedirects(
            self.client.post(toggle_url),
            f"{reverse('users:login')}?next={toggle_url}",
        )

    def test_user_can_add_and_remove_favorite(self):
        self.client.force_login(self.user)
        url = reverse("projects:toggle_favorite", args=[self.project.id])

        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.user.favorites.filter(id=self.project.id).exists())

        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.user.favorites.filter(id=self.project.id).exists())

    def test_favorites_page_contains_only_user_favorites(self):
        other_project = Project.objects.create(name="Other project", owner=self.owner)
        self.user.favorites.add(self.project)
        self.client.force_login(self.user)

        response = self.client.get(reverse("projects:favorites"))

        self.assertContains(response, self.project.name)
        self.assertNotContains(response, other_project.name)

    def test_favorite_button_is_on_list_and_detail_pages_for_logged_in_user(self):
        self.client.force_login(self.user)

        list_response = self.client.get(reverse("projects:list"))
        detail_response = self.client.get(
            reverse("projects:detail", args=[self.project.id]),
        )

        self.assertContains(list_response, "project-fav-icon")
        self.assertContains(detail_response, "project-fav-icon")

    def test_guest_does_not_see_favorite_button(self):
        list_response = self.client.get(reverse("projects:list"))
        detail_response = self.client.get(
            reverse("projects:detail", args=[self.project.id]),
        )

        self.assertNotContains(list_response, 'class="project-fav-icon')
        self.assertNotContains(detail_response, 'class="project-fav-icon')

    def test_favorite_button_label_reflects_current_state(self):
        self.client.force_login(self.user)
        detail_url = reverse("projects:detail", args=[self.project.id])

        response = self.client.get(detail_url)
        self.assertContains(response, 'aria-label="Добавить в избранное"')

        self.user.favorites.add(self.project)
        response = self.client.get(detail_url)
        self.assertContains(response, 'aria-label="Удалить из избранного"')

    def test_favorites_are_paginated_by_twelve(self):
        projects = [
            Project.objects.create(name=f"Favorite {index}", owner=self.owner)
            for index in range(13)
        ]
        self.user.favorites.add(*projects)
        self.client.force_login(self.user)

        response = self.client.get(reverse("projects:favorites"))

        self.assertEqual(len(response.context["projects"]), 12)
        self.assertTrue(response.context["projects"].has_next())

    def test_projects_are_sorted_newest_first(self):
        older_project = Project.objects.create(name="Older", owner=self.owner)
        newer_project = Project.objects.create(name="Newer", owner=self.owner)
        Project.objects.filter(id=older_project.id).update(
            created_at=timezone.now() - timedelta(days=1),
        )

        response = self.client.get(reverse("projects:list"))

        self.assertEqual(list(response.context["projects"])[0], newer_project)

    def test_project_title_uses_project_name(self):
        response = self.client.get(
            reverse("projects:detail", args=[self.project.id]),
        )

        self.assertContains(response, f"<title>{self.project.name}</title>", html=True)

    def test_only_owner_sees_participants(self):
        self.project.participants.add(self.user)
        detail_url = reverse("projects:detail", args=[self.project.id])

        guest_response = self.client.get(detail_url)
        self.assertNotContains(guest_response, "Участники проекта")

        self.client.force_login(self.user)
        member_response = self.client.get(detail_url)
        self.assertNotContains(member_response, "Участники проекта")

        self.client.force_login(self.owner)
        owner_response = self.client.get(detail_url)
        self.assertContains(owner_response, "Участники проекта")

    def test_only_owner_can_complete_project(self):
        complete_url = reverse("projects:complete", args=[self.project.id])
        self.client.force_login(self.user)

        response = self.client.post(complete_url)

        self.assertEqual(response.status_code, 404)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.STATUS_OPEN)

        self.client.force_login(self.owner)
        response = self.client.post(complete_url)
        self.assertEqual(response.status_code, 200)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.STATUS_CLOSED)

    def test_user_cannot_join_closed_project(self):
        self.project.status = Project.STATUS_CLOSED
        self.project.save(update_fields=["status"])
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("projects:toggle_participate", args=[self.project.id]),
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.project.participants.filter(id=self.user.id).exists())


class UserVariantOneFilterTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password=PASSWORD,
            name="Current",
            surname="User",
        )
        self.favorite_owner = self.create_user("favorite-owner@example.com")
        self.participating_owner = self.create_user("participating-owner@example.com")
        self.interested_user = self.create_user("interested@example.com")
        self.participant = self.create_user("participant@example.com")
        self.unrelated_user = self.create_user("unrelated@example.com")

        favorite_project = Project.objects.create(
            name="Favorite",
            owner=self.favorite_owner,
        )
        favorite_project.favorited_by.add(self.user)

        participating_project = Project.objects.create(
            name="Participating",
            owner=self.participating_owner,
        )
        participating_project.participants.add(self.user)

        own_project = Project.objects.create(name="Mine", owner=self.user)
        own_project.favorited_by.add(self.interested_user)
        own_project.participants.add(self.participant)

        self.client.force_login(self.user)

    @staticmethod
    def create_user(email):
        return User.objects.create_user(
            email=email,
            password=PASSWORD,
            name=email.split("@")[0],
            surname="User",
        )

    def assert_filter_returns(self, filter_name, expected_user):
        response = self.client.get(reverse("users:list"), {"filter": filter_name})
        users = list(response.context["participants"])

        self.assertEqual(users, [expected_user])
        self.assertEqual(response.context["active_filter"], filter_name)

    def test_filters_users_by_variant_one_relations(self):
        cases = [
            ("owners-of-favorite-projects", self.favorite_owner),
            ("owners-of-participating-projects", self.participating_owner),
            ("interested-in-my-projects", self.interested_user),
            ("participants-of-my-projects", self.participant),
        ]
        for filter_name, expected_user in cases:
            with self.subTest(filter_name=filter_name):
                self.assert_filter_returns(filter_name, expected_user)
