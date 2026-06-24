<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import DashboardView from './views/DashboardView.vue';
import WorkbenchView from './views/WorkbenchView.vue';
import DemoView from './views/DemoView.vue';
import AuditView from './views/AuditView.vue';
import EvaluationView from './views/EvaluationView.vue';
import AdminView from './views/AdminView.vue';
import MethodView from './views/MethodView.vue';
import ToolFirewallView from './views/ToolFirewallView.vue';
import { API_BASE, WORKSPACE_STORAGE_KEY, fetchSystemStatus, getWorkspaceId, setWorkspaceId } from './api/client';

const routes = [
  {
    path: '/',
    label: 'Dashboard',
    component: DashboardView,
    props: () => ({ navigate, systemStatus: systemStatus.value, workspaceId: workspaceId.value }),
  },
  { path: '/method', label: 'Method', component: MethodView },
  { path: '/workbench', label: 'Workbench', component: WorkbenchView },
  { path: '/tool-firewall', label: 'Firewall', component: ToolFirewallView },
  { path: '/demo', label: 'Demo', component: DemoView },
  { path: '/audits', label: 'Audits', component: AuditView },
  {
    path: '/admin',
    label: 'Admin',
    component: AdminView,
    props: () => ({ systemStatus: systemStatus.value, workspaceId: workspaceId.value }),
  },
  { path: '/evaluation', label: 'Evaluation', component: EvaluationView },
];

const currentPath = ref(window.location.hash.slice(1) || '/');
const workspaceId = ref(getWorkspaceId());
const workspaceDraft = ref(workspaceId.value);
const workspaceStatus = ref('');
const systemStatus = ref({
  status: 'checking',
  label: 'Checking',
  summary: 'Checking API health and readiness...',
  authConfigured: false,
});
let statusTimer;
let workspaceNoticeTimer;

function syncRoute() {
  currentPath.value = window.location.hash.slice(1) || '/';
}

function navigate(path) {
  window.location.hash = path;
}

function syncWorkspaceFromStorage(event) {
  if (event?.key && event.key !== WORKSPACE_STORAGE_KEY) return;
  const nextWorkspaceId = getWorkspaceId();
  workspaceId.value = nextWorkspaceId;
  workspaceDraft.value = nextWorkspaceId;
  workspaceStatus.value = `Workspace ${nextWorkspaceId} controls audit isolation.`;
  refreshSystemStatus();
}

function applyWorkspace() {
  const nextWorkspaceId = setWorkspaceId(workspaceDraft.value);
  workspaceId.value = nextWorkspaceId;
  workspaceDraft.value = nextWorkspaceId;
  workspaceStatus.value = `Workspace ${nextWorkspaceId} controls audit isolation.`;
  refreshSystemStatus();
  window.clearTimeout(workspaceNoticeTimer);
  workspaceNoticeTimer = window.setTimeout(() => {
    workspaceStatus.value = `Current workspace: ${nextWorkspaceId}`;
  }, 2400);
}

async function refreshSystemStatus() {
  systemStatus.value = {
    ...systemStatus.value,
    status: 'checking',
    label: 'Checking',
  };
  systemStatus.value = await fetchSystemStatus();
}

onMounted(() => {
  window.addEventListener('hashchange', syncRoute);
  window.addEventListener('storage', syncWorkspaceFromStorage);
  refreshSystemStatus();
  statusTimer = window.setInterval(refreshSystemStatus, 30000);
  workspaceStatus.value = `Current workspace: ${workspaceId.value}`;
});
onUnmounted(() => {
  window.removeEventListener('hashchange', syncRoute);
  window.removeEventListener('storage', syncWorkspaceFromStorage);
  window.clearInterval(statusTimer);
  window.clearTimeout(workspaceNoticeTimer);
});

const activeRoute = computed(() => routes.find((route) => route.path === currentPath.value) || routes[0]);
const activeRouteProps = computed(() => activeRoute.value.props?.() || {});
const apiHost = computed(() => API_BASE.replace(/^https?:\/\//, ''));
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <button class="brand" type="button" @click="navigate('/')">
        <span class="brand-mark">GF</span>
        <span>
          <strong>GuardFlow</strong>
          <small>AI security control plane</small>
        </span>
      </button>

      <nav class="nav-links" aria-label="Primary navigation">
        <button
          v-for="route in routes"
          :key="route.path"
          type="button"
          :class="{ active: activeRoute.path === route.path }"
          @click="navigate(route.path)"
        >
          {{ route.label }}
        </button>
      </nav>

      <div class="topbar-actions">
        <form class="workspace-switcher" @submit.prevent="applyWorkspace">
          <label for="workspace-id">Workspace</label>
          <input
            id="workspace-id"
            v-model.trim="workspaceDraft"
            type="text"
            name="workspace"
            spellcheck="false"
            autocomplete="off"
            placeholder="default"
            aria-describedby="workspace-help"
          />
          <button type="submit">Set</button>
          <small id="workspace-help">{{ workspaceStatus }}</small>
        </form>

        <button
          class="api-pill"
          :class="`status-${systemStatus.status}`"
          type="button"
          :title="`${systemStatus.summary} Auth ${systemStatus.authConfigured ? 'enabled' : 'not configured'}. Workspace ${workspaceId}.`"
          @click="refreshSystemStatus"
        >
          <span class="pulse-dot"></span>
          <span>
            <strong>{{ systemStatus.label }}</strong>
            <small>API {{ apiHost }}</small>
          </span>
        </button>
      </div>
    </header>

    <main>
      <component :is="activeRoute.component" v-bind="activeRouteProps" />
    </main>
  </div>
</template>
