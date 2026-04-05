<script setup lang="ts">
import { reactive, onMounted } from 'vue';
import axios from 'axios';
import { FunnelIcon, MagnifyingGlassIcon, StarIcon, ChartBarIcon } from '@heroicons/vue/24/solid';

const categories = [
  { id: 'movie', name: '电影' },
  { id: 'tv', name: '电视剧' },
  { id: 'anime', name: '动漫' },
];

const filters = reactive({
  category: 'movie',
  yearStart: '',
  yearEnd: '',
  ratingMin: 8.5,
  ratingMax: 10.0,
  minVotes: 5000,
});

const state = reactive({
  items: [] as any[],
  loading: false,
  page: 1,
  hasMore: true,
  error: '',
  stats: {
    scanned: 0,
    found: 0
  }
});

const search = async (resetPage = true) => {
  if (resetPage) {
    state.page = 1;
    state.items = [];
    state.error = '';
  }

  state.loading = true;
  try {
    const params = {
      category: filters.category,
      year_start: filters.yearStart || undefined,
      year_end: filters.yearEnd || undefined,
      rating_min: filters.ratingMin || undefined,
      rating_max: filters.ratingMax || undefined,
      min_rating_count: filters.minVotes || 0,
      page: state.page,
      _t: Date.now() // 防止缓存
    };
    
    const res = await axios.get('/api/search', { params });
    
    if (res.data.status === 'success') {
      if (resetPage) {
        state.items = res.data.data;
      } else {
        state.items = [...state.items, ...res.data.data];
      }
      state.hasMore = res.data.has_more;
      state.stats.scanned = res.data.scanned_count || 0;
      state.stats.found = res.data.total_found || 0;
    } else if (res.data.status === 'error') {
      state.error = res.data.message;
    }
  } catch (err: any) {
    state.error = err.response?.data?.detail || err.message || '获取数据失败';
  } finally {
    state.loading = false;
  }
};

const loadMore = () => {
  if (state.loading || !state.hasMore) return;
  state.page += 1;
  search(false);
};

const getImageUrl = (coverUrl: string) => {
  if (!coverUrl) return '';
  return `/api/image?url=${encodeURIComponent(coverUrl)}`;
};

const formatCount = (count: number) => {
  if (!count) return '少于100';
  if (count >= 10000) {
    return (count / 10000).toFixed(1) + '万';
  }
  return count.toString();
};

onMounted(() => {
  search(true);
});
</script>

<template>
  <div class="min-h-screen bg-gray-100 text-gray-900">
    <!-- Top Header -->
    <header class="bg-green-600 text-white shadow-md py-4">
      <div class="max-w-7xl mx-auto px-4 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <span class="text-2xl font-black italic tracking-tighter">DOUBAN+</span>
          <h1 class="text-lg font-medium opacity-90">内容深度探索器</h1>
        </div>
        <div v-if="state.stats.scanned > 0" class="hidden sm:flex items-center gap-4 text-xs">
          <span class="bg-green-700 px-2 py-1 rounded">已扫描: {{ state.stats.scanned }}</span>
          <span class="bg-green-800 px-2 py-1 rounded">符合: {{ state.stats.found }}</span>
        </div>
      </div>
    </header>

    <div class="max-w-7xl mx-auto px-4 py-6">
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-6">
        
        <!-- Left Selection Panel (Visible) -->
        <aside class="lg:col-span-3 space-y-6">
          <div class="bg-white rounded-xl shadow-sm overflow-hidden border border-gray-200">
            <div class="bg-gray-50 px-4 py-3 border-b border-gray-200 flex items-center gap-2 font-bold text-gray-700">
              <FunnelIcon class="w-4 h-4" />
              筛选配置
            </div>
            
            <div class="p-4 space-y-5">
              <!-- Category -->
              <div>
                <label class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2 block">作品分类</label>
                <div class="grid grid-cols-3 gap-2">
                  <button 
                    v-for="cat in categories" 
                    :key="cat.id"
                    @click="filters.category = cat.id; search(true)"
                    :class="[
                      'py-2 text-sm font-medium rounded-md transition-all border',
                      filters.category === cat.id 
                        ? 'bg-green-50 border-green-500 text-green-700' 
                        : 'bg-white border-gray-200 text-gray-600 hover:border-gray-300'
                    ]"
                  >
                    {{ cat.name }}
                  </button>
                </div>
              </div>

              <!-- Year Range -->
              <div>
                <label class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2 block">首播年份区间</label>
                <div class="flex items-center gap-2">
                  <input 
                    v-model="filters.yearStart" 
                    type="number" 
                    placeholder="2010"
                    class="w-full bg-gray-50 border border-gray-200 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 outline-none"
                  />
                  <span class="text-gray-300">至</span>
                  <input 
                    v-model="filters.yearEnd" 
                    type="number" 
                    placeholder="2025"
                    class="w-full bg-gray-50 border border-gray-200 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 outline-none"
                  />
                </div>
              </div>

              <!-- Min Rating -->
              <div>
                <label class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2 block">最低评分要求 ({{ filters.ratingMin }})</label>
                <input 
                  v-model="filters.ratingMin" 
                  type="range" 
                  min="0" 
                  max="10" 
                  step="0.1"
                  class="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-green-600"
                />
                <div class="flex justify-between text-[10px] text-gray-400 mt-1">
                  <span>0分</span>
                  <span>5分</span>
                  <span>10分</span>
                </div>
              </div>

              <!-- Min Votes (THIS IS THE SELECTOR) -->
              <div>
                <label class="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2 block">评价人数下限</label>
                <select 
                  v-model="filters.minVotes"
                  class="w-full bg-gray-50 border border-gray-200 rounded-md px-3 py-2 text-sm focus:ring-2 focus:ring-green-500 outline-none cursor-pointer"
                >
                  <option :value="0">不限评价人数</option>
                  <option :value="1000">> 1,000 人评价</option>
                  <option :value="5000">> 5,000 人评价</option>
                  <option :value="10000">> 10,000 人评价</option>
                  <option :value="50000">> 50,000 人评价</option>
                  <option :value="100000">> 100,000 人评价</option>
                </select>
                <p class="text-[10px] text-gray-400 mt-1 italic">注：新片建议选 1000 人以下</p>
              </div>

              <!-- Action Button -->
              <button 
                @click="search(true)"
                :disabled="state.loading"
                class="w-full bg-green-600 hover:bg-green-700 text-white font-bold py-3 rounded-lg shadow-lg shadow-green-200 transition-all flex items-center justify-center gap-2 disabled:opacity-50"
              >
                <MagnifyingGlassIcon v-if="!state.loading" class="w-5 h-5" />
                <div v-else class="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                {{ state.loading ? '深度扫描中...' : '开始全局探索' }}
              </button>
            </div>
          </div>

          <!-- Mobile Stats -->
          <div v-if="state.stats.scanned > 0" class="sm:hidden bg-white p-4 rounded-xl border border-gray-200 text-xs flex justify-around">
            <div class="text-center"><div class="font-bold text-gray-400">已扫描</div><div>{{ state.stats.scanned }}</div></div>
            <div class="text-center"><div class="font-bold text-gray-400">符合</div><div class="text-green-600 font-bold">{{ state.stats.found }}</div></div>
          </div>
        </aside>

        <!-- Right Content Area -->
        <main class="lg:col-span-9">
          <!-- Error Bar -->
          <div v-if="state.error" class="bg-red-50 border border-red-100 text-red-600 p-4 rounded-xl mb-6 text-sm flex items-center gap-3">
            <span class="text-lg">⚠️</span>
            {{ state.error }}
          </div>

          <!-- Grid -->
          <div v-if="state.loading && state.page === 1" class="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-6">
            <div v-for="i in 8" :key="i" class="animate-pulse space-y-3">
              <div class="aspect-[2/3] bg-gray-200 rounded-xl"></div>
              <div class="h-4 bg-gray-200 rounded w-3/4"></div>
              <div class="h-3 bg-gray-200 rounded w-1/2"></div>
            </div>
          </div>

          <div v-else-if="state.items.length === 0" class="bg-white rounded-2xl border-2 border-dashed border-gray-200 py-24 text-center">
            <div class="text-5xl mb-4">🔍</div>
            <h3 class="text-xl font-bold text-gray-400">未发现符合条件的作品</h3>
            <p class="text-gray-400 mt-2 text-sm px-6">2025-2026年高分作品极其罕见，请尝试下调“评分”或“评价人数”门槛</p>
          </div>

          <div v-else>
            <div class="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-6">
              <a 
                v-for="item in state.items" 
                :key="item.id" 
                :href="item.url" 
                target="_blank"
                class="group relative bg-white rounded-xl overflow-hidden border border-gray-200 hover:shadow-xl hover:border-green-300 transition-all"
              >
                <!-- Image -->
                <div class="aspect-[2/3] overflow-hidden bg-gray-100 relative">
                  <img 
                    :src="getImageUrl(item.cover)" 
                    :alt="item.title"
                    class="w-full h-full object-cover group-hover:scale-110 transition-transform duration-500"
                    loading="lazy"
                  />
                  <!-- Score Overlay -->
                  <div class="absolute top-2 right-2 bg-black/60 backdrop-blur-md text-yellow-400 px-2 py-1 rounded text-xs font-black flex items-center gap-1">
                    <StarIcon class="w-3 h-3" />
                    {{ item.rate.toFixed(1) }}
                  </div>
                </div>
                <!-- Info -->
                <div class="p-3">
                  <h3 class="font-bold text-gray-800 line-clamp-1 group-hover:text-green-600 transition-colors text-sm">
                    {{ item.title }}
                  </h3>
                  <div class="mt-2 flex items-center justify-between">
                    <div class="text-[10px] text-gray-400 flex items-center gap-1">
                      <ChartBarIcon class="w-3 h-3" />
                      {{ formatCount(item.rating_count) }}人评价
                    </div>
                  </div>
                </div>
              </a>
            </div>

            <!-- More -->
            <div v-if="state.hasMore" class="mt-12 text-center">
              <button 
                @click="loadMore" 
                :disabled="state.loading"
                class="px-10 py-3 bg-white border border-gray-300 rounded-full font-bold text-gray-600 hover:bg-gray-50 transition-all disabled:opacity-50"
              >
                {{ state.loading ? '正在加载更多...' : '查看更多作品' }}
              </button>
            </div>
          </div>
        </main>

      </div>
    </div>
  </div>
</template>

<style>
/* 简单的全局样式重置 */
body { margin: 0; padding: 0; }
</style>
