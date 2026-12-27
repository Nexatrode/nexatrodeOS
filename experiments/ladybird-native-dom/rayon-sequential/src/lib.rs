//! Sequential execution adapter for Ladybird's first NexatrodeOS profile.
//!
//! The upstream layout and style algorithms keep their Rayon call sites, but
//! NexatrodeOS currently has no in-process worker-thread runtime. This crate
//! executes every submitted job on the caller, in order. It provides no
//! parallelism and must not be used as evidence of a threaded runtime.
#![no_std]

use alloc::string::String;
use core::marker::PhantomData;

extern crate alloc;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Yield {
    Executed,
}

pub fn current_thread_index() -> Option<usize> {
    Some(0)
}

pub fn current_num_threads() -> usize {
    1
}

pub fn yield_now() -> Option<Yield> {
    Some(Yield::Executed)
}

#[derive(Clone, Copy, Debug)]
pub struct BuildError;

pub struct ThreadPoolBuilder {
    threads: usize,
}

impl ThreadPoolBuilder {
    pub fn new() -> Self {
        Self { threads: 1 }
    }

    pub fn num_threads(mut self, threads: usize) -> Self {
        self.threads = threads;
        self
    }

    pub fn stack_size(self, _bytes: usize) -> Self {
        self
    }

    pub fn thread_name<F>(self, _name: F) -> Self
    where
        F: FnMut(usize) -> String,
    {
        self
    }

    pub fn start_handler<F>(self, _handler: F) -> Self
    where
        F: Fn(usize) + Send + Sync + 'static,
    {
        self
    }

    pub fn build(self) -> Result<ThreadPool, BuildError> {
        let _ = self.threads;
        Ok(ThreadPool)
    }
}

pub struct ThreadPool;

impl ThreadPool {
    pub fn current_num_threads(&self) -> usize {
        1
    }

    pub fn current_thread_index(&self) -> Option<usize> {
        Some(0)
    }

    pub fn install<OP, R>(&self, operation: OP) -> R
    where
        OP: FnOnce() -> R + Send,
        R: Send,
    {
        operation()
    }

    pub fn in_place_scope<'scope, OP, R>(&self, operation: OP) -> R
    where
        OP: FnOnce(&Scope<'scope>) -> R,
    {
        operation(&Scope { _scope: PhantomData })
    }

    pub fn in_place_scope_fifo<'scope, OP, R>(&self, operation: OP) -> R
    where
        OP: FnOnce(&ScopeFifo<'scope>) -> R,
    {
        operation(&Scope { _scope: PhantomData })
    }
}

pub struct Scope<'scope> {
    _scope: PhantomData<&'scope mut &'scope ()>,
}

pub type ScopeFifo<'scope> = Scope<'scope>;

impl<'scope> Scope<'scope> {
    pub fn spawn<F>(&self, job: F)
    where
        F: FnOnce(&Scope<'scope>) + Send + 'scope,
    {
        job(self)
    }

    pub fn spawn_fifo<F>(&self, job: F)
    where
        F: FnOnce(&Scope<'scope>) + Send + 'scope,
    {
        job(self)
    }
}

pub fn in_place_scope<'scope, OP, R>(operation: OP) -> R
where
    OP: FnOnce(&Scope<'scope>) -> R,
{
    operation(&Scope { _scope: PhantomData })
}

pub mod prelude {
    pub use crate::{IntoParallelIterator, ParallelIterator, ParallelSlice, ParallelSliceMut};
}

pub trait IntoParallelIterator {
    type Item;
    type Iter: Iterator<Item = Self::Item>;

    fn into_par_iter(self) -> Self::Iter;
}

impl<T> IntoParallelIterator for alloc::vec::Vec<T> {
    type Item = T;
    type Iter = alloc::vec::IntoIter<T>;

    fn into_par_iter(self) -> Self::Iter {
        self.into_iter()
    }
}

pub trait ParallelSlice<T> {
    fn par_chunks(&self, chunk_size: usize) -> core::slice::Chunks<'_, T>;
}

impl<T> ParallelSlice<T> for [T] {
    fn par_chunks(&self, chunk_size: usize) -> core::slice::Chunks<'_, T> {
        self.chunks(chunk_size)
    }
}

pub trait ParallelSliceMut<T> {
    fn par_chunks_mut(&mut self, chunk_size: usize) -> core::slice::ChunksMut<'_, T>;
}

impl<T> ParallelSliceMut<T> for [T] {
    fn par_chunks_mut(&mut self, chunk_size: usize) -> core::slice::ChunksMut<'_, T> {
        self.chunks_mut(chunk_size)
    }
}

pub trait ParallelIterator: Iterator + Sized {
    fn map_init<INIT, MAP, State, Output>(self, init: INIT, map: MAP) -> MapInit<Self, INIT, MAP, State>
    where
        INIT: FnMut() -> State,
        MAP: FnMut(&mut State, Self::Item) -> Output,
    {
        MapInit {
            iter: self,
            state: None,
            init,
            map,
            _types: PhantomData,
        }
    }

    fn reduce<IDENTITY, REDUCE>(mut self, mut identity: IDENTITY, mut reduce: REDUCE) -> Self::Item
    where
        IDENTITY: FnMut() -> Self::Item,
        REDUCE: FnMut(Self::Item, Self::Item) -> Self::Item,
    {
        let Some(first) = self.next() else {
            return identity();
        };
        self.fold(first, |accumulator, item| reduce(accumulator, item))
    }

    fn collect_into_vec(mut self, target: &mut alloc::vec::Vec<Self::Item>) {
        target.extend(&mut self);
    }
}

impl<I: Iterator> ParallelIterator for I {}

pub struct MapInit<I, INIT, MAP, State> {
    iter: I,
    state: Option<State>,
    init: INIT,
    map: MAP,
    _types: PhantomData<fn() -> State>,
}

impl<I, INIT, MAP, State, Output> Iterator for MapInit<I, INIT, MAP, State>
where
    I: Iterator,
    INIT: FnMut() -> State,
    MAP: FnMut(&mut State, I::Item) -> Output,
{
    type Item = Output;

    fn next(&mut self) -> Option<Self::Item> {
        let item = self.iter.next()?;
        let state = self.state.get_or_insert_with(&mut self.init);
        Some((self.map)(state, item))
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.iter.size_hint()
    }
}
