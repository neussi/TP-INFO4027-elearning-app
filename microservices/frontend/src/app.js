function elearningApp() {
  return {
    tab: 'home',
    courses: [],
    categories: [],
    enrollments: [],
    topics: [],
    notifications: [],
    users: [],
    selectedCourse: null,
    selectedTopic: null,
    comments: [],
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    token: localStorage.getItem('token') || '',
    nodeInfo: { service: '-', node: '-' },
    stats: { courses: 0, comments: 0, topics: 0, enrollments: 0 },
    lbResults: [],
    lbTesting: false,

    filters: { level: '', category_id: '', search: '' },
    toast: { show: false, message: '', type: 'info' },

    loginForm: { username: '', password: '' },
    registerForm: { username: '', email: '', password: '', first_name: '', last_name: '', user_type: 'STUDENT', level: 'L1' },
    courseForm: { title: '', description: '', level: 'L1', category_id: '', video_url: '', duration: 10, difficulty: 'BEGINNER' },
    commentText: '',
    topicForm: { title: '', content: '' },
    postText: '',
    docForm: { title: '', file: null },

    async init() {
      await this.loadCategories();
      await this.loadCourses();
      await this.loadStats();
      if (this.token) {
        await this.refreshMe();
      }
    },

    notify(message, type = 'info') {
      this.toast = { show: true, message, type };
      setTimeout(() => { this.toast.show = false; }, 3500);
    },

    async api(url, options = {}) {
      const headers = options.headers || {};
      if (this.token) {
        headers['Authorization'] = `Bearer ${this.token}`;
      }
      if (!(options.body instanceof FormData) && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
      }
      const res = await fetch(url, { ...options, headers });
      const svc = res.headers.get('X-Service');
      const node = res.headers.get('X-Node-Name');
      if (svc || node) {
        this.nodeInfo = { service: svc || '-', node: node || '-' };
      }
      if (res.status === 204) return null;
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || 'Erreur API');
      }
      return data;
    },

    async refreshMe() {
      try {
        this.user = await this.api('/api/v1/auth/me');
        localStorage.setItem('user', JSON.stringify(this.user));
        await this.loadEnrollments();
        await this.loadNotifications();
      } catch {
        this.logout();
      }
    },

    async login() {
      try {
        const data = await this.api('/api/v1/auth/login', {
          method: 'POST',
          body: JSON.stringify(this.loginForm),
        });
        this.token = data.access_token;
        this.user = data.user;
        localStorage.setItem('token', this.token);
        localStorage.setItem('user', JSON.stringify(this.user));
        this.notify('Connexion réussie !', 'success');
        this.tab = 'courses';
        await this.loadEnrollments();
        await this.loadNotifications();
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async register() {
      try {
        const data = await this.api('/api/v1/auth/register', {
          method: 'POST',
          body: JSON.stringify(this.registerForm),
        });
        this.token = data.access_token;
        this.user = data.user;
        localStorage.setItem('token', this.token);
        localStorage.setItem('user', JSON.stringify(this.user));
        this.notify('Compte créé avec succès !', 'success');
        this.tab = 'courses';
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    logout() {
      this.token = '';
      this.user = null;
      this.enrollments = [];
      this.notifications = [];
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      this.tab = 'courses';
      this.notify('Déconnecté');
    },

    async loadCategories() {
      try {
        this.categories = await this.api('/api/v1/categories');
      } catch {}
    },

    async loadCourses() {
      const params = new URLSearchParams();
      if (this.filters.level) params.set('level', this.filters.level);
      if (this.filters.category_id) params.set('category_id', this.filters.category_id);
      if (this.filters.search) params.set('search', this.filters.search);
      try {
        this.courses = await this.api('/api/v1/courses?' + params.toString());
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async openCourse(id) {
      try {
        this.selectedCourse = await this.api(`/api/v1/courses/${id}`);
        this.comments = await this.api(`/api/v1/comments/course/${id}`);
        this.tab = 'course-detail';
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async enroll(courseId) {
      if (!this.token) return (this.tab = 'login');
      try {
        await this.api(`/api/v1/courses/${courseId}/enroll`, { method: 'POST' });
        this.notify('Inscription confirmée !', 'success');
        await this.loadEnrollments();
        await this.openCourse(courseId);
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async loadEnrollments() {
      if (!this.token) return;
      try {
        this.enrollments = await this.api('/api/v1/enrollments/my');
      } catch {}
    },

    async updateProgress(enrollmentId, progress) {
      try {
        await this.api(`/api/v1/enrollments/${enrollmentId}/progress`, {
          method: 'PATCH',
          body: JSON.stringify({ progress: Number(progress) }),
        });
        await this.loadEnrollments();
        this.notify('Progression mise à jour', 'success');
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async addComment() {
      if (!this.commentText.trim() || !this.selectedCourse) return;
      try {
        await this.api('/api/v1/comments', {
          method: 'POST',
          body: JSON.stringify({ course_id: this.selectedCourse.id, content: this.commentText }),
        });
        this.commentText = '';
        this.comments = await this.api(`/api/v1/comments/course/${this.selectedCourse.id}`);
        this.notify('Commentaire publié', 'success');
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async createCourse() {
      try {
        const payload = { ...this.courseForm, category_id: this.courseForm.category_id ? Number(this.courseForm.category_id) : null };
        await this.api('/api/v1/courses', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.courseForm = { title: '', description: '', level: 'L1', category_id: '', video_url: '', duration: 10, difficulty: 'BEGINNER' };
        this.notify('Cours créé !', 'success');
        await this.loadCourses();
        this.tab = 'courses';
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async uploadDoc(courseId) {
      if (!this.docForm.file || !this.docForm.title) return;
      const fd = new FormData();
      fd.append('title', this.docForm.title);
      fd.append('file', this.docForm.file);
      try {
        await this.api(`/api/v1/courses/${courseId}/documents`, { method: 'POST', body: fd });
        this.docForm = { title: '', file: null };
        this.notify('Document ajouté !', 'success');
        await this.openCourse(courseId);
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async loadForum() {
      try {
        this.topics = await this.api('/api/v1/forum/topics');
      } catch {}
    },

    async createTopic() {
      try {
        await this.api('/api/v1/forum/topics', {
          method: 'POST',
          body: JSON.stringify(this.topicForm),
        });
        this.topicForm = { title: '', content: '' };
        await this.loadForum();
        this.notify('Sujet créé !', 'success');
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async addPost(topicId) {
      if (!this.postText.trim()) return;
      try {
        await this.api(`/api/v1/forum/topics/${topicId}/posts`, {
          method: 'POST',
          body: JSON.stringify({ content: this.postText }),
        });
        this.postText = '';
        this.selectedTopic = await this.api(`/api/v1/forum/topics/${topicId}`);
        await this.loadForum();
      } catch (e) {
        this.notify(e.message, 'error');
      }
    },

    async loadNotifications() {
      if (!this.token) return;
      try {
        this.notifications = await this.api('/api/v1/notifications');
      } catch {}
    },

    async loadStats() {
      try {
        const [cStats, mStats] = await Promise.all([
          this.api('/api/v1/courses/stats/summary'),
          this.api('/api/v1/stats/overview'),
        ]);
        this.stats = {
          courses: cStats.total_courses || 0,
          enrollments: cStats.total_enrollments || 0,
          comments: mStats.total_comments || 0,
          topics: mStats.total_forum_topics || 0,
        };
      } catch {}
    },

    async loadUsers() {
      if (!this.user || this.user.user_type !== 'ADMIN') return;
      try {
        this.users = await this.api('/api/v1/users');
      } catch {}
    },

    async testArchitecture() {
      this.lbTesting = true;
      this.lbResults = [];
      for (let i = 1; i <= 4; i++) {
        const t0 = performance.now();
        try {
          const res = await fetch('/api/v1/courses?t=' + Date.now() + i);
          const ms = Math.round(performance.now() - t0);
          this.lbResults.push({
            req: i,
            node: res.headers.get('X-Node-Name') || 'unknown',
            service: res.headers.get('X-Service') || 'course-service',
            status: res.status,
            ms,
          });
        } catch (e) {
          this.lbResults.push({ req: i, node: 'error', service: '-', status: 500, ms: 0 });
        }
      }
      this.lbTesting = false;
    },
  };
}
